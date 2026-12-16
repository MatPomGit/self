using UnityEngine;

// Three UI-controlled scene variants for controlled A-B-A comparisons.
public sealed class WiRRW06OptimizationDemo : MonoBehaviour
{
    [SerializeField] private GameObject highDetailRoot;
    [SerializeField] private GameObject lowDetailRoot;
    [SerializeField] private GameObject transparentOverlays;

    public int CurrentVariantId { get; private set; }
    public int Phase { get; private set; }

    private void Start() => ShowBaseline();

    public void ShowBaseline() => Apply(0);
    public void ShowLowDetail() => Apply(1);
    public void ShowWithoutOverlays() => Apply(2);

    private void Apply(int variant)
    {
        if (!highDetailRoot || !lowDetailRoot || !transparentOverlays)
        {
            Debug.LogError("W06: assign all three scene roots in the Inspector.");
            return;
        }

        highDetailRoot.SetActive(variant != 1);
        lowDetailRoot.SetActive(variant == 1);
        transparentOverlays.SetActive(variant != 2);
        CurrentVariantId = variant;
        Phase++;
    }
}
