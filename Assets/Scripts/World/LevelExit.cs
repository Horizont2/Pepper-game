using System.Collections;
using UnityEngine;
using UnityEngine.Events;
using UnityEngine.SceneManagement;

/// <summary>
/// The way out of the level. Its object stays off until the window opens; walking into it
/// ends the level.
///
/// The sequence: the controls go. With all the seeds, the Pepper walks over to the flowerpot
/// and plants them, and a sprout pops up. Then it hops onto the window's bottom rail and goes
/// out, getting smaller as it goes. The screen fades and the next scene loads: out of the
/// kitchen window is the street, and past the street the field the Pepper is going home to.
/// The last level's exit shows the end card instead.
///
/// The fade and the end card are UI, and the UI comes from the Figma designs: both are scene
/// objects assigned here, never built in code. This only drives the fade's alpha and switches
/// the card on. Without them, and with no next scene, the sequence still plays and ends on
/// the open window.
///
/// The Pepper is moved as a kinematic body with its velocity set each physics step, so the
/// animator, which reads the velocity, plays the run, the jump and the fall by itself.
/// </summary>
[RequireComponent(typeof(Collider2D))]
public class LevelExit : MonoBehaviour
{
    [Header("The Pepper")]
    [SerializeField] private PepperController player;
    [SerializeField] private PepperCombat combat;
    [SerializeField] private PepperParry parry;
    [SerializeField] private HealthComponent playerHealth;
    [SerializeField] private Rigidbody2D playerBody;
    [Tooltip("Optional. Faded out as the Pepper goes out of the window.")]
    [SerializeField] private SpriteRenderer playerSprite;

    [Header("The way out")]
    [Tooltip("The trigger the Pepper walks into, on this object.")]
    [SerializeField] private Collider2D trigger;
    [Tooltip("Where the Pepper stands to plant the seeds, next to the flowerpot. Only its x is used.")]
    [SerializeField] private Transform standSpot;
    [SerializeField] private float walkSpeed = 2.4f;
    [Tooltip("Where the hop lands: on the window's bottom rail, in the open window.")]
    [SerializeField] private Transform hopTarget;
    [Tooltip("How high the hop rises above where it starts.")]
    [SerializeField] private float hopHeight = 0.8f;
    [SerializeField] private float hopTime = 0.5f;
    [Tooltip("Out of the window: the Pepper rises a little and shrinks, as if walking away " +
             "into the distance, over this long.")]
    [SerializeField] private float outTime = 0.7f;
    [SerializeField] private float outRise = 0.35f;
    [Range(0.05f, 1f)]
    [SerializeField] private float outScale = 0.35f;

    [Header("The seeds")]
    [Tooltip("The seed counter. With enough in it, the Pepper plants them before it leaves.")]
    [SerializeField] private ResourceCounter seeds;
    [SerializeField] private int seedsNeeded = 3;
    [Tooltip("The sprout in the flowerpot. Keep it switched off in the scene. With Grow Time above " +
             "zero it grows in by scale; once it has its own animation, set Grow Time to 0 " +
             "and switching it on plays that instead.")]
    [SerializeField] private Transform sprout;
    [Tooltip("The pause by the pot before the sprout comes up.")]
    [SerializeField] private float plantDelay = 0.4f;
    [SerializeField] private float growTime = 0.45f;
    [Tooltip("How long the Pepper stands and looks at the sprout before it goes.")]
    [SerializeField] private float admireTime = 1.1f;

    [Header("Ending (Figma UI)")]
    [Tooltip("Optional. A full-screen CanvasGroup from the Figma UI, faded from 0 to 1 once " +
             "the Pepper is out. Leave its alpha at 0 in the scene.")]
    [SerializeField] private CanvasGroup fade;
    [SerializeField] private float fadeDelay = 0.4f;
    [SerializeField] private float fadeTime = 1.2f;
    [Tooltip("Optional, for the last level. The end card from the Figma UI, switched on after the fade.")]
    [SerializeField] private GameObject endCard;

    [Header("Next")]
    [Tooltip("The scene this way out leads to, loaded after the fade: the kitchen's is the street. " +
             "Empty for the last level. It has to be in the Build Settings' scene list.")]
    [SerializeField] private string nextScene;
    [Tooltip("Optional. Where the gems are handed over to the next scene. Health is not: the " +
             "next level starts at full health.")]
    [SerializeField] private RunProgress runProgress;
    [Tooltip("The gem counter on the Player, whose total is handed over.")]
    [SerializeField] private ResourceCounter gems;

    [Header("Events")]
    [Tooltip("The controls have just gone. The music's ending cue goes here.")]
    [SerializeField] private UnityEvent onExitStarted = new UnityEvent();
    [Tooltip("The sprout has popped up.")]
    [SerializeField] private UnityEvent onSprouted = new UnityEvent();
    [Tooltip("Everything has played, the end card included.")]
    [SerializeField] private UnityEvent onFinished = new UnityEvent();

    public UnityEvent OnExitStarted => onExitStarted;
    public UnityEvent OnSprouted => onSprouted;
    public UnityEvent OnFinished => onFinished;

    public bool IsExiting { get; private set; }

    private bool playerInside;

    // While exiting, nothing hurts the Pepper: the rat may still be close behind
    private bool AbsorbEverything(Vector2 source) => true;

    private void Awake()
    {
        if (player == null) Debug.LogError($"[LevelExit] player is not assigned on '{name}'.", this);
        if (playerBody == null) Debug.LogError($"[LevelExit] playerBody is not assigned on '{name}'.", this);
        if (trigger == null) Debug.LogError($"[LevelExit] trigger is not assigned on '{name}'.", this);
        if (hopTarget == null) Debug.LogWarning($"[LevelExit] hopTarget is not assigned on '{name}'; the Pepper will leave from where it stands.", this);
        if (!string.IsNullOrEmpty(nextScene) && !Application.CanStreamedLevelBeLoaded(nextScene))
            Debug.LogError($"[LevelExit] the next scene '{nextScene}' is not in the Build Settings' scene list; nothing will load.", this);
    }

    private void OnDisable()
    {
        if (IsExiting && playerHealth != null) playerHealth.DamageAbsorber -= AbsorbEverything;
    }

    private void OnTriggerEnter2D(Collider2D other)
    {
        if (IsPlayer(other)) playerInside = true;
    }

    private void OnTriggerExit2D(Collider2D other)
    {
        if (IsPlayer(other)) playerInside = false;
    }

    private void FixedUpdate()
    {
        if (IsExiting || !playerInside) return;
        if (playerHealth != null && !playerHealth.IsAlive) return;

        // Only from the ground. The body goes kinematic for the sequence, and a Pepper that
        // jumped in would otherwise hang in the air for the walk.
        if (!player.IsGrounded) return;

        StartCoroutine(ExitRoutine());
    }

    private bool IsPlayer(Collider2D other) => player != null && other.gameObject == player.gameObject;

    private IEnumerator ExitRoutine()
    {
        IsExiting = true;
        TakeControl();
        onExitStarted.Invoke();

        // The planting, when all the seeds came along. Without them the Pepper leaves from
        // where it stopped.
        if (seeds != null && sprout != null && seeds.Amount >= seedsNeeded)
        {
            if (standSpot != null) yield return WalkTo(standSpot.position.x);
            yield return new WaitForSeconds(plantDelay);
            yield return Grow();
            onSprouted.Invoke();
            yield return new WaitForSeconds(admireTime);
        }

        if (hopTarget != null)
        {
            player.FaceTowards(hopTarget.position.x);
            yield return Hop(playerBody.position, hopTarget.position);
        }

        yield return GoOut();

        if (fade != null)
        {
            yield return new WaitForSecondsRealtime(fadeDelay);
            for (float t = 0f; t < fadeTime; t += Time.unscaledDeltaTime)
            {
                fade.alpha = t / fadeTime;
                yield return null;
            }
            fade.alpha = 1f;
        }

        if (endCard != null) endCard.SetActive(true);
        onFinished.Invoke();

        if (string.IsNullOrEmpty(nextScene)) yield break;
        if (runProgress != null && gems != null) runProgress.HandOver(gems.Amount);
        SceneManager.LoadScene(nextScene);
    }

    /// <summary>Everything that could be mid-action is cancelled, then switched off - as on a death.</summary>
    private void TakeControl()
    {
        player.CancelActions();
        if (combat != null) combat.CancelAttack();
        if (parry != null) parry.CancelParry();

        player.enabled = false;
        if (combat != null) combat.enabled = false;
        if (parry != null) parry.enabled = false;

        if (playerHealth != null) playerHealth.DamageAbsorber += AbsorbEverything;

        playerBody.bodyType = RigidbodyType2D.Kinematic;
        playerBody.linearVelocity = Vector2.zero;
    }

    private IEnumerator WalkTo(float x)
    {
        player.FaceTowards(x);

        while (Mathf.Abs(x - playerBody.position.x) > 0.005f)
        {
            float step = walkSpeed * Time.fixedDeltaTime;
            float dx = Mathf.Clamp(x - playerBody.position.x, -step, step);
            playerBody.linearVelocity = new Vector2(dx / Time.fixedDeltaTime, 0f);
            yield return new WaitForFixedUpdate();
        }
        playerBody.linearVelocity = Vector2.zero;
    }

    /// <summary>
    /// A ballistic arc from one point to another in exactly hopTime, peaking hopHeight above
    /// the start. Each step's velocity is the one that lands the body on the arc's next
    /// point, so it ends exactly on the target with nothing to snap.
    /// </summary>
    private IEnumerator Hop(Vector2 from, Vector2 to)
    {
        float dy = to.y - from.y;
        float apex = Mathf.Max(hopHeight, dy + 0.05f);

        // Rise to the apex, then come down to the target: solving both for the launch speed
        // and the gravity gives these two, with the target reached on the way down
        float vy = 2f * apex / hopTime * (1f + Mathf.Sqrt(1f - dy / apex));
        float g = vy * vy / (2f * apex);
        float vx = (to.x - from.x) / hopTime;

        for (float t = 0f; t < hopTime;)
        {
            // The arc is x = vx t, y = vy t - g t^2 / 2; this step covers t to next
            float next = Mathf.Min(t + Time.fixedDeltaTime, hopTime);
            Vector2 step = new Vector2(vx * (next - t), vy * (next - t) - 0.5f * g * (next * next - t * t));
            playerBody.linearVelocity = step / Time.fixedDeltaTime;
            yield return new WaitForFixedUpdate();
            t = next;
        }
        playerBody.linearVelocity = Vector2.zero;
    }

    private IEnumerator GoOut()
    {
        Transform body = player.transform;
        Vector3 startScale = body.localScale;
        Vector2 start = playerBody.position;
        Color startColour = playerSprite != null ? playerSprite.color : Color.white;

        for (float t = 0f; t < outTime; t += Time.deltaTime)
        {
            float k = t / outTime;
            float eased = k * k * (3f - 2f * k);

            // Uniform, keeping the sign of x, which is the facing
            body.localScale = startScale * Mathf.Lerp(1f, outScale, eased);
            playerBody.position = start + Vector2.up * (outRise * eased);
            if (playerSprite != null)
                playerSprite.color = new Color(startColour.r, startColour.g, startColour.b, startColour.a * (1f - eased));

            yield return null;
        }

        body.localScale = startScale * outScale;
        if (playerSprite != null) playerSprite.color = new Color(startColour.r, startColour.g, startColour.b, 0f);
    }

    private IEnumerator Grow()
    {
        Vector3 rest = sprout.localScale;
        sprout.gameObject.SetActive(true);
        if (growTime <= 0f) yield break;

        for (float t = 0f; t < growTime; t += Time.deltaTime)
        {
            // Overshoots a little and settles: a pop, not a slide
            float k = t / growTime - 1f;
            float s = 1f + 2.70158f * k * k * k + 1.70158f * k * k;
            sprout.localScale = rest * s;
            yield return null;
        }
        sprout.localScale = rest;
    }

    private void OnDrawGizmosSelected()
    {
        Gizmos.color = new Color(1f, 0.85f, 0.3f, 0.9f);
        if (standSpot != null) Gizmos.DrawWireSphere(standSpot.position, 0.1f);
        if (hopTarget != null) Gizmos.DrawWireSphere(hopTarget.position, 0.12f);
    }
}
