using UnityEngine;
using UnityEngine.Events;

/// <summary>
/// Throws the Pepper straight up. Two kitchen things do this: a pot whose lid bursts on a
/// timer, and a sponge that bounces it on every landing.
///
/// The throw goes through <see cref="PepperController.Launch"/>, which keeps the jump button
/// from cutting it short. Letting go of jump halves a normal jump, and it would halve a
/// throw the same way - the Pepper never pressed anything, yet lost half the height.
///
/// Sits on the object that owns the collider, because that is where Unity sends contacts.
/// The collider never moves: on a static body it must not, so the sponge's squash goes on
/// a child that holds only the sprite.
/// </summary>
[RequireComponent(typeof(Collider2D))]
public class Launcher : MonoBehaviour
{
    public enum Mode
    {
        /// <summary>Throws whatever lands on top of it, every time. The sponge.</summary>
        OnLanding,

        /// <summary>Idle, a tell, then a burst that throws whatever stands in it. The steam pot.</summary>
        Timed,
    }

    private enum Phase
    {
        Idle,
        Warning,
        Burst,
    }

    [Header("References")]
    [Tooltip("The Pepper. A scene object, so it is assigned per instance.")]
    [SerializeField] private PepperController player;
    [Tooltip("On landing: the solid collider the Pepper lands on. Timed: the trigger the " +
             "burst fills. Either way it is on this object.")]
    [SerializeField] private Collider2D zone;

    [Header("Throw")]
    [SerializeField] private Mode mode = Mode.OnLanding;
    [Tooltip("The upward speed a throw sets, in units/s. The Pepper's own jump is 8. " +
             "Tools/level1/check.py says how high each value carries it.")]
    [SerializeField] private float launchSpeed = 12f;

    [Header("Timed")]
    [SerializeField] private float idleTime = 1.8f;
    [Tooltip("The tell: how long the lid rattles before it bursts.")]
    [SerializeField] private float warningTime = 0.6f;
    [Tooltip("How long the burst throws anything that steps into it.")]
    [SerializeField] private float burstTime = 0.4f;
    [Tooltip("Seconds into the cycle it starts at. Puts neighbours out of step with each other.")]
    [SerializeField] private float cycleOffset;
    [Tooltip("Optional. Shown during the tell.")]
    [SerializeField] private GameObject warningVisual;
    [Tooltip("Optional. Shown during the burst - the steam column.")]
    [SerializeField] private GameObject burstVisual;

    [Header("On Landing")]
    [Tooltip("Optional child holding the sprite, squashed on each throw. Never the object " +
             "with the collider.")]
    [SerializeField] private Transform squashVisual;
    [Range(0f, 0.9f)]
    [SerializeField] private float squashAmount = 0.35f;
    [SerializeField] private float squashTime = 0.18f;
    [Tooltip("After a throw, how long before the next one can fire. One landing reports " +
             "contact for several physics steps, and each would otherwise throw again.")]
    [SerializeField] private float rearmTime = 0.15f;

    [Header("Events")]
    [Tooltip("Timed: the tell has started. The lid's rattle.")]
    [SerializeField] private UnityEvent onWarning = new UnityEvent();
    [Tooltip("Timed: the burst has started, whether or not anything is thrown. The steam.")]
    [SerializeField] private UnityEvent onBurst = new UnityEvent();
    [Tooltip("The Pepper was thrown. The sponge's squish.")]
    [SerializeField] private UnityEvent onLaunched = new UnityEvent();

    public UnityEvent OnWarning => onWarning;
    public UnityEvent OnBurst => onBurst;
    public UnityEvent OnLaunched => onLaunched;

    // The Pepper's bottom may sit this far below the top face and still count as on top.
    // Box2D keeps bodies a contact skin apart, and a landing on the corner settles a hair low.
    private const float TopTolerance = 0.05f;

    private Phase phase = Phase.Idle;
    private float cycleStart;
    private bool playerInside;
    private bool thrownThisBurst;
    private float rearmAt;
    private float squashLeft;
    private Vector3 squashRestScale = Vector3.one;

    private float CycleLength => idleTime + warningTime + burstTime;

    private void Awake()
    {
        if (player == null) Debug.LogWarning($"[Launcher] player is not assigned on '{name}'; it will throw nothing.", this);
        if (zone == null) Debug.LogError($"[Launcher] zone is not assigned on '{name}'.", this);
        else if (mode == Mode.Timed && !zone.isTrigger)
            Debug.LogWarning($"[Launcher] the timed zone on '{name}' is not a trigger; the Pepper will stand on it instead of in it.", this);

        if (squashVisual != null) squashRestScale = squashVisual.localScale;
    }

    private void OnEnable()
    {
        cycleStart = Time.time;
        phase = Phase.Idle;
        playerInside = false;
        ShowPhase(mode == Mode.Timed ? PhaseAt(cycleOffset) : Phase.Idle);
    }

    private void FixedUpdate()
    {
        if (mode != Mode.Timed) return;

        Phase now = PhaseAt(Time.time - cycleStart + cycleOffset);
        if (now != phase) ShowPhase(now);

        // Checked every step rather than on the trigger's own callbacks: a Pepper that
        // stands still on the lid can fall asleep, and a sleeping body stops reporting
        // that it is still inside. Entering and leaving are reported either way.
        if (phase == Phase.Burst && playerInside && !thrownThisBurst)
        {
            thrownThisBurst = Throw();
        }
    }

    private void Update()
    {
        if (squashVisual == null || squashLeft <= 0f) return;

        squashLeft -= Time.deltaTime;
        float t = Mathf.Clamp01(squashLeft / squashTime);
        float squash = squashAmount * t * t;

        // Squashed down and spread out, keeping roughly the same area
        squashVisual.localScale = Vector3.Scale(squashRestScale, new Vector3(1f + squash * 0.5f, 1f - squash, 1f));
    }

    private Phase PhaseAt(float time)
    {
        float t = Mathf.Repeat(time, Mathf.Max(CycleLength, 0.01f));
        if (t < idleTime) return Phase.Idle;
        if (t < idleTime + warningTime) return Phase.Warning;
        return Phase.Burst;
    }

    private void ShowPhase(Phase next)
    {
        phase = next;

        if (warningVisual != null) warningVisual.SetActive(phase == Phase.Warning);
        if (burstVisual != null) burstVisual.SetActive(phase == Phase.Burst);

        if (phase == Phase.Burst)
        {
            thrownThisBurst = false;
            onBurst.Invoke();
        }
        if (phase == Phase.Warning) onWarning.Invoke();
    }

    private void OnTriggerEnter2D(Collider2D other)
    {
        if (IsPlayer(other)) playerInside = true;
    }

    private void OnTriggerExit2D(Collider2D other)
    {
        if (IsPlayer(other)) playerInside = false;
    }

    private void OnCollisionEnter2D(Collision2D collision) => ThrowIfLanded(collision);

    // Stay as well as Enter: a Pepper that came down while it could not be thrown - in the
    // middle of a dash - would otherwise stand on the sponge for good.
    private void OnCollisionStay2D(Collision2D collision) => ThrowIfLanded(collision);

    private void ThrowIfLanded(Collision2D collision)
    {
        if (mode != Mode.OnLanding || zone == null) return;
        if (!IsPlayer(collision.collider) || Time.time < rearmAt) return;

        // From above only. Brushing the side from the water is not a landing.
        if (collision.collider.bounds.min.y < zone.bounds.max.y - TopTolerance) return;

        Throw();
    }

    /// <summary>Throws the Pepper and says whether it took. It does not mid-dash.</summary>
    private bool Throw()
    {
        if (!player.Launch(new Vector2(0f, launchSpeed))) return false;

        rearmAt = Time.time + rearmTime;
        if (squashVisual != null) squashLeft = squashTime;

        onLaunched.Invoke();
        return true;
    }

    private bool IsPlayer(Collider2D other) => player != null && other.gameObject == player.gameObject;

    private void OnDrawGizmosSelected()
    {
        if (zone == null) return;

        // The throw's reach, ignoring the apex hang: v^2 / 2g with the Pepper's gravity of 3
        float reach = launchSpeed * launchSpeed / (2f * 9.81f * 3f);
        Vector3 top = new Vector3(zone.bounds.center.x, zone.bounds.max.y, 0f);

        Gizmos.color = new Color(0.4f, 0.8f, 1f, 0.8f);
        Gizmos.DrawLine(top, top + Vector3.up * reach);
        Gizmos.DrawWireCube(top + Vector3.up * reach, new Vector3(0.3f, 0.02f, 0f));
    }
}
