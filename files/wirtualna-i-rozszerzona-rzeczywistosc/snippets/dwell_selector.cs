using UnityEngine;

// Jeden ciagly okres spojrzenia moze wywolac najwyzej jedna aktywacje
public class DwellSelector : MonoBehaviour
{
    [SerializeField, Min(0.05f)] private float dwellTime = 0.8f;
    private float gazeStart;
    private bool gazing;
    private bool activated;

    public void GazeEnter()
    {
        if (gazing || activated)
            return;

        gazing = true;
        gazeStart = Time.unscaledTime;
    }

    public void GazeExit()
    {
        gazing = false;
        activated = false;
        gazeStart = 0f;
    }

    private void OnDisable() => GazeExit();

    private void Update()
    {
        if (!gazing || activated || Time.unscaledTime - gazeStart < dwellTime)
            return;

        activated = true;
        Select();
    }

    private void Select()
    {
        Debug.Log("Selected by dwell");
    }
}
