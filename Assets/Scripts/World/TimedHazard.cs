using System;
using UnityEngine;
using UnityEngine.Events;

/// <summary>
/// A kitchen thing that hurts on a loop: the knife, a burner, the drip from the tap. It
/// walks through its phases in order, forever. Some phases hurt; the one before a harmful
/// phase is the tell, and reading it is the whole skill.
///
/// Each phase can show a visual of its own, shake it and play an animator state, so the
/// pictures of today and the drawn animation of later both run off the same list. Each
/// phase has its own event as it starts, wired in the Inspector: that is where its sound is.
/// </summary>
[RequireComponent(typeof(Collider2D))]
public class TimedHazard : MonoBehaviour
{
    [Serializable]
    public class Phase
    {
        [Tooltip("For the Inspector, and for code listening to OnPhaseStarted.")]
        public string name = "phase";
        [Min(0.01f)] public float duration = 1f;
        [Tooltip("The Pepper is hurt while it is inside the trigger during this phase.")]
        public bool harmful;
        [Tooltip("Optional. Shown during this phase and hidden otherwise. Phases may share one.")]
        public GameObject visual;
        [Tooltip("How far the visual jitters during this phase, in units. For a tell.")]
        public float shake;
        [Tooltip("Optional. Played on the animator as the phase starts, once there is art.")]
        public string animationState;
        [Tooltip("Fires as the phase starts. The tell's sound and the strike's go here.")]
        public UnityEvent onStarted = new UnityEvent();

        // Where the visual sits when it is not shaking. Read once, before anything shakes.
        [NonSerialized] public Vector3 restPosition;
    }

    [Header("References")]
    [Tooltip("The Pepper. A scene object, so it is assigned per instance.")]
    [SerializeField] private PepperController player;
    [SerializeField] private HealthComponent playerHealth;
    [Tooltip("The area that hurts during a harmful phase. On this object.")]
    [SerializeField] private Collider2D trigger;
    [Tooltip("Optional, for when the hazard is drawn. Each phase can name a state to play.")]
    [SerializeField] private Animator animator;

    [Header("Cycle")]
    [SerializeField] private Phase[] phases = new Phase[0];
    [Tooltip("Seconds into the cycle it starts at. Puts two neighbours out of step.")]
    [SerializeField] private float cycleOffset;

    [Header("Damage")]
    [SerializeField] private int damage = 20;
    [Tooltip("While the Pepper stays in it, how often it strikes again. The Pepper's own " +
             "i-frames decide whether a strike lands; this keeps a parry, which answers every " +
             "strike it sees with a hit stop, from answering one per physics step.")]
    [SerializeField] private float strikeInterval = 0.3f;

    /// <summary>Carries the phase's name as it starts, for code. Sound is wired per phase.</summary>
    public event Action<string> OnPhaseStarted;

    public bool IsHarmful => current >= 0 && phases[current].harmful;

    private int current = -1;
    private float cycleStart;
    private float cycleLength;
    private bool playerInside;
    private float nextStrikeAt;

    private void Awake()
    {
        if (trigger == null) Debug.LogError($"[TimedHazard] trigger is not assigned on '{name}'.", this);
        else if (!trigger.isTrigger)
            Debug.LogWarning($"[TimedHazard] the collider on '{name}' is not a trigger; the Pepper will stand on it.", this);

        if (phases.Length == 0) Debug.LogWarning($"[TimedHazard] '{name}' has no phases and will do nothing.", this);

        cycleLength = 0f;
        foreach (Phase phase in phases)
        {
            cycleLength += Mathf.Max(phase.duration, 0.01f);
            if (phase.visual != null) phase.restPosition = phase.visual.transform.localPosition;
        }
    }

    private void OnEnable()
    {
        cycleStart = Time.time;
        current = -1;
        playerInside = false;
        if (phases.Length > 0) EnterPhase(PhaseAt(cycleOffset));
    }

    private void FixedUpdate()
    {
        if (phases.Length == 0) return;

        int now = PhaseAt(Time.time - cycleStart + cycleOffset);
        if (now != current) EnterPhase(now);

        // Checked every step rather than on the trigger's own callbacks: a Pepper standing
        // still in the flame can fall asleep, and a sleeping body stops reporting that it
        // is still inside. Entering and leaving are reported either way.
        if (IsHarmful && playerInside && playerHealth != null && Time.time >= nextStrikeAt)
        {
            nextStrikeAt = Time.time + strikeInterval;
            playerHealth.TakeDamage(damage, trigger != null ? (Vector2)trigger.bounds.center : (Vector2)transform.position);
        }
    }

    private void Update()
    {
        if (current < 0) return;

        Phase phase = phases[current];
        if (phase.visual == null || phase.shake <= 0f) return;

        // Two sines a prime apart rather than random noise: a jitter that reads as a rattle
        // and does not jump about from frame to frame
        float t = Time.time;
        Vector3 offset = new Vector3(Mathf.Sin(t * 71f), Mathf.Sin(t * 89f) * 0.5f, 0f) * phase.shake;
        phase.visual.transform.localPosition = phase.restPosition + offset;
    }

    private int PhaseAt(float time)
    {
        float t = Mathf.Repeat(time, Mathf.Max(cycleLength, 0.01f));
        for (int i = 0; i < phases.Length; i++)
        {
            t -= Mathf.Max(phases[i].duration, 0.01f);
            if (t < 0f) return i;
        }
        return phases.Length - 1;
    }

    private void EnterPhase(int index)
    {
        bool wasHarmful = IsHarmful;
        Phase next = phases[index];

        // Every other phase's visual off first and this one's on last, so a visual that two
        // phases share stays lit across the change. Back to rest as well, out of any shake.
        foreach (Phase phase in phases)
        {
            if (phase.visual == null) continue;
            phase.visual.transform.localPosition = phase.restPosition;
            if (phase.visual != next.visual) phase.visual.SetActive(false);
        }
        if (next.visual != null) next.visual.SetActive(true);

        if (animator != null && !string.IsNullOrEmpty(next.animationState)) animator.Play(next.animationState);

        current = index;

        // The moment it turns harmful it strikes at once, whatever the last strike was
        if (next.harmful && !wasHarmful) nextStrikeAt = Time.time;

        next.onStarted?.Invoke();
        OnPhaseStarted?.Invoke(next.name);
    }

    private void OnTriggerEnter2D(Collider2D other)
    {
        if (IsPlayer(other)) playerInside = true;
    }

    private void OnTriggerExit2D(Collider2D other)
    {
        if (IsPlayer(other)) playerInside = false;
    }

    private bool IsPlayer(Collider2D other) => player != null && other.gameObject == player.gameObject;
}
