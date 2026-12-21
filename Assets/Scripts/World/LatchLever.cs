using UnityEngine;
using UnityEngine.Events;

/// <summary>
/// The window latch: a lever standing upright on the sill. Landing on top of it knocks it
/// flat, once, and that is what opens the window.
///
/// A landing is read from the contact, the same way the sponge reads one: the Pepper's feet
/// have to be at the lever's top, so walking into its side or bumping it from below does
/// nothing. Once pulled it stays pulled. The upright collider switches off and the Pepper
/// drops onto the sill as the lever falls under it, which is most of what sells the clunk.
///
/// The look is two scene objects, one per pose. The fall is a short swing of the down pose
/// about its own pivot, so put that pivot on the hinge; the art then only needs the two poses.
/// </summary>
[RequireComponent(typeof(Collider2D))]
public class LatchLever : MonoBehaviour
{
    [Header("References")]
    [Tooltip("The Pepper. A scene object, so it is assigned per instance.")]
    [SerializeField] private PepperController player;
    [Tooltip("The upright lever's solid collider, on this object. Switched off once pulled.")]
    [SerializeField] private Collider2D body;
    [Tooltip("The upright pose. Hidden once pulled.")]
    [SerializeField] private GameObject upLook;
    [Tooltip("The knocked-flat pose, pivoting on the hinge. Shown once pulled.")]
    [SerializeField] private Transform downLook;

    [Header("Feel")]
    [Tooltip("How long the lever takes to fall flat.")]
    [SerializeField] private float fallTime = 0.14f;
    [Tooltip("The angle the down pose starts its fall from, in degrees from its resting " +
             "angle. 90 starts it upright, where the up pose was.")]
    [SerializeField] private float fallFrom = 90f;

    [Header("Events")]
    [Tooltip("Raised once, the moment the lever is knocked over. Wire the window's Open " +
             "here, and the clunk.")]
    [SerializeField] private UnityEvent onPulled = new UnityEvent();

    /// <summary>For code that wants to listen as well as the Inspector wiring.</summary>
    public UnityEvent OnPulled => onPulled;

    public bool IsPulled { get; private set; }

    // As on the Launcher: the feet may settle this far below the top face and still be on it
    private const float TopTolerance = 0.05f;

    private Quaternion downRest = Quaternion.identity;
    private float fallLeft;

    private void Awake()
    {
        if (player == null) Debug.LogWarning($"[LatchLever] player is not assigned on '{name}'; it can never be pulled.", this);
        if (body == null) Debug.LogError($"[LatchLever] body is not assigned on '{name}'.", this);

        if (downLook != null) downRest = downLook.localRotation;
    }

    private void Update()
    {
        if (downLook == null || fallLeft <= 0f) return;

        fallLeft -= Time.deltaTime;
        float t = 1f - Mathf.Clamp01(fallLeft / Mathf.Max(fallTime, 0.0001f));

        // Accelerating, like a lever that tips past its balance point and drops
        float angle = fallFrom * (1f - t * t);
        downLook.localRotation = downRest * Quaternion.Euler(0f, 0f, angle);
    }

    private void OnCollisionEnter2D(Collision2D collision) => PullIfLanded(collision);

    // Stay as well: a Pepper that stood on it before it could count, or slid onto it from
    // the corner, is still standing on it.
    private void OnCollisionStay2D(Collision2D collision) => PullIfLanded(collision);

    private void PullIfLanded(Collision2D collision)
    {
        if (IsPulled || body == null || player == null) return;
        if (collision.collider.gameObject != player.gameObject) return;

        // From above only
        if (collision.collider.bounds.min.y < body.bounds.max.y - TopTolerance) return;

        Pull();
    }

    /// <summary>Knock the lever over. Safe to call more than once; only the first counts.</summary>
    public void Pull()
    {
        if (IsPulled) return;
        IsPulled = true;

        if (body != null) body.enabled = false;
        if (upLook != null) upLook.SetActive(false);
        if (downLook != null)
        {
            downLook.gameObject.SetActive(true);
            downLook.localRotation = downRest * Quaternion.Euler(0f, 0f, fallFrom);
            fallLeft = fallTime;
        }

        onPulled.Invoke();
    }
}
