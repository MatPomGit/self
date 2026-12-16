using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Text;
using Unity.Profiling;
using UnityEngine;

// Per-frame CPU main-thread samples; GPU and runtime metrics are collected separately.
public sealed class UnityFrameTimeRecorder : MonoBehaviour
{
    [SerializeField] private WiRRW06OptimizationDemo sceneVariants;
    [SerializeField, Range(5, 240)] private int settleFramesAfterChange = 45;
    [SerializeField, Min(1000)] private int maxSamples = 54000;

    private struct Sample
    {
        public int frame;
        public double elapsedSeconds;
        public double mainThreadMs;
        public int variant;
        public int phase;
    }

    private ProfilerRecorder mainThread;
    private List<Sample> samples;
    private int previousPhase = int.MinValue;
    private int settling;
    private bool missingCounterWarned;
    private bool sampleLimitReported;

    private void OnEnable()
    {
        samples = new List<Sample>(Mathf.Min(maxSamples, 54000));
        mainThread = ProfilerRecorder.StartNew(
            ProfilerCategory.Internal, "CPU Main Thread Frame Time", 1);
        previousPhase = int.MinValue;
        settling = 0;
        missingCounterWarned = false;
        sampleLimitReported = false;
        if (!sceneVariants)
            Debug.LogError("W06: assign WiRRW06OptimizationDemo to the recorder.");
    }

    private void LateUpdate()
    {
        int phase = sceneVariants ? sceneVariants.Phase : 0;
        if (phase != previousPhase)
        {
            previousPhase = phase;
            settling = settleFramesAfterChange;
        }

        if (settling > 0)
        {
            settling--;
            return;
        }

        if (samples.Count >= maxSamples)
        {
            if (!sampleLimitReported)
            {
                Debug.LogWarning("W06: sample limit reached; export the CSV and start a new recording.");
                sampleLimitReported = true;
            }
            return;
        }

        if (!mainThread.Valid)
        {
            if (!missingCounterWarned)
            {
                Debug.LogWarning("W06: CPU counter unavailable; no value reported.");
                missingCounterWarned = true;
            }
            return;
        }

        long nanoseconds = mainThread.LastValue;
        if (nanoseconds <= 0)
            return;

        samples.Add(new Sample
        {
            frame = Time.frameCount,
            elapsedSeconds = Time.realtimeSinceStartupAsDouble,
            mainThreadMs = nanoseconds / 1_000_000.0,
            variant = sceneVariants ? sceneVariants.CurrentVariantId : 0,
            phase = phase
        });
    }

    // Call from a UI button, or allow automatic export when the component is disabled.
    public void ExportCsv()
    {
        if (samples == null || samples.Count == 0)
            return;

        var csv = new StringBuilder(samples.Count * 48);
        csv.AppendLine("observed_frame,elapsed_seconds,cpu_main_thread_ms,variant_id,phase");
        foreach (Sample sample in samples)
        {
            csv.Append(sample.frame).Append(',')
               .Append(sample.elapsedSeconds.ToString("F4", CultureInfo.InvariantCulture)).Append(',')
               .Append(sample.mainThreadMs.ToString("F4", CultureInfo.InvariantCulture)).Append(',')
               .Append(sample.variant).Append(',')
               .Append(sample.phase).AppendLine();
        }

        try
        {
            string file = "wirr_w06_cpu_" + DateTime.UtcNow.ToString("yyyyMMdd_HHmmss_fff",
                CultureInfo.InvariantCulture) + ".csv";
            string destination = Path.Combine(Application.persistentDataPath, file);
            File.WriteAllText(destination, csv.ToString(), Encoding.UTF8);
            Debug.Log("W06: CPU samples saved to " + destination);
        }
        catch (Exception error) when (error is IOException || error is UnauthorizedAccessException)
        {
            Debug.LogError("W06: CSV export failed: " + error.Message);
        }
    }

    private void OnDisable()
    {
        try { ExportCsv(); }
        finally { mainThread.Dispose(); }
    }
}
