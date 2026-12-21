using UnityEngine;
using UnityEngine.Events;

/// <summary>
/// The kitchen window. Shut, it is the goal the player has been walking toward; opened by
/// the latch, it swings out into the garden, the evening light comes in and the way out
/// goes live.
///
/// Opening is a swap between scene objects, wired in the Inspector: the shut glass goes,
/// the open view, the light, the leaves and the exit zone come. Nothing is spawned.
///
/// The swing: a casement opening outward is seen from inside as its sash narrowing toward
/// the hinge. Each sash is a transform whose pivot is its hinge and whose resting x scale
/// is the narrow, open look. The swing starts it at full width, where the shut window was,
/// and eases it down to that rest.
/// </summary>
public class WindowGate : MonoBehaviour
{
    [Header("Swap")]
    [Tooltip("Shown while shut and hidden once open: the glass and its bars.")]
    [SerializeField] private GameObject[] hideWhenOpen;
    [Tooltip("Hidden while shut and shown once open: the garden, the sashes, the evening " +
             "light, the leaves, the exit zone.")]
    [SerializeField] private GameObject[] showWhenOpen;

    [Header("Swing")]
    [Tooltip("The open sashes, each pivoting on its hinge. Their x scale in the scene is the " +
             "fully open look.")]
    [SerializeField] private Transform[] sashes;
    [Tooltip("How long the window takes to swing open.")]
    [SerializeField] private float swingTime = 0.7f;

    [Header("Events")]
    [Tooltip("Raised once, as the window starts to swing. The creak and the birdsong go here.")]
    [SerializeField] private UnityEvent onOpened = new UnityEvent();

    /// <summary>For code that wants to listen as well as the Inspector wiring.</summary>
    public UnityEvent OnOpened => onOpened;

    public bool IsOpen { get; private set; }

    private Vector3[] sashRest;
    private float swingLeft;

    private void Awake()
    {
        sashRest = new Vector3[sashes != null ? sashes.Length : 0];
        for (int i = 0; i < sashRest.Length; i++)
            if (sashes[i] != null) sashRest[i] = sashes[i].localScale;
    }

    private void Update()
    {
        if (swingLeft <= 0f) return;

        swingLeft = Mathf.Max(0f, swingLeft - Time.deltaTime);
        float t = 1f - swingLeft / Mathf.Max(swingTime, 0.0001f);

        // Ease out: the push sends it fast, the hinge slows it
        float eased = 1f - (1f - t) * (1f - t);
        for (int i = 0; i < sashRest.Length; i++)
        {
            if (sashes[i] == null) continue;

            // The sign of the rest scale is kept, so a sash mirrored with a negative x
            // still narrows toward its own hinge
            Vector3 rest = sashRest[i];
            float full = Mathf.Sign(rest.x);
            sashes[i].localScale = new Vector3(Mathf.Lerp(full, rest.x, eased), rest.y, rest.z);
        }
    }

    /// <summary>Open the window. Wired to the latch. Only the first call does anything.</summary>
    public void Open()
    {
        if (IsOpen) return;
        IsOpen = true;

        if (hideWhenOpen != null)
            foreach (GameObject go in hideWhenOpen)
                if (go != null) go.SetActive(false);

        if (showWhenOpen != null)
            foreach (GameObject go in showWhenOpen)
                if (go != null) go.SetActive(true);

        // Start the swing from shut. The sashes were just switched on, and this frame's
        // render would otherwise show them already open for one frame.
        for (int i = 0; i < sashRest.Length; i++)
            if (sashes[i] != null)
                sashes[i].localScale = new Vector3(Mathf.Sign(sashRest[i].x), sashRest[i].y, sashRest[i].z);
        swingLeft = swingTime;

        onOpened.Invoke();
    }
}
