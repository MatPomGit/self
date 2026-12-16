using UnityEngine;
using UnityEngine.Events;

// Jednointeraktorowa bramka dydaktyczna. NIE jest funkcja bezpieczenstwa maszyny
public sealed class WiRRW05InteractionGate : MonoBehaviour
{
    [SerializeField, Min(0.01f)] private float maxAge = 0.15f;
    [SerializeField] private UnityEvent onAccepted;

#if UNITY_EDITOR
    // Tylko symulacja w edytorze. NIE jest pomiarem sledzenia headsetu
    [SerializeField] private bool simulateFreshPoseInEditor;
#endif

    private bool hovered;
    private bool selected;
    private bool consumed;
    private bool trackingValid;
    private float lastSampleTime = float.NegativeInfinity;

#if UNITY_EDITOR
    private void Update()
    {
        if (simulateFreshPoseInEditor)
            ReportTrackingSample();
        // Po wylaczeniu symulacji probka starzeje sie i bramka ja odrzuca
    }
#endif

    private void OnDisable() => ReportTrackingLost();

    // Podlacz do rzeczywistego dostawcy probek lub jawnej symulacji w edytorze
    public void ReportTrackingSample()
    {
        trackingValid = true;
        lastSampleTime = Time.unscaledTime;
    }

    public void ReportTrackingLost()
    {
        trackingValid = false;
        HoverExit();
    }

    // Interactable Events w XR Grab Interactable; jedna para interaktor–cel
    public void HoverEnter() => hovered = true;

    public void HoverExit()
    {
        hovered = false;
        selected = false;
        consumed = false;
    }

    public void SelectEnter()
    {
        if (!selected && !consumed)
            selected = hovered && IsFresh();
    }

    public void SelectExit()
    {
        selected = false;
        consumed = false;
    }

    public void Activate()
    {
        if (!CanExecute())
        {
            selected = false;
            consumed = true;
            Debug.LogWarning("W05: odrzucono aktywacje; ponow wybor.");
            return;
        }

        consumed = true; // Przed wywolaniem zdarzenia, takze przy reentrancji
        onAccepted?.Invoke();
        Debug.Log("W05: zaakceptowano jednorazowa aktywacje.");
    }

    private bool CanExecute() =>
        hovered && selected && !consumed && IsFresh();

    private bool IsFresh()
    {
        float age = Time.unscaledTime - lastSampleTime;
        return trackingValid && maxAge > 0f && !float.IsInfinity(maxAge)
            && age >= 0f && age <= maxAge;
    }
}
