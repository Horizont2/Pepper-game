using System;
using System.Collections;
using UnityEngine;
using UnityEngine.Events;

/// <summary>
/// The way into a level: a short beat before the controls are handed over, so each scene
/// opens where the last one left off. In the kitchen the Pepper slides out of the grocery bag
/// it was brought home in and tumbles onto the cutting board; on the street it comes out of the
/// kitchen window onto the ledge; in the field it climbs out of the crate the farmer set down,
/// the truck pulling away.
///
/// The Pepper appears at From - smaller and faded in from nothing, if it comes from further
/// back - and comes forward to Step Out, growing to its size. Then it hops to Land On, turning
/// over in the air if Hop Turns says so, and the controls are back. Meanwhile the props listed
/// under Props move on their own: the truck drives off and is switched off once out of sight.
///
/// It plays once, as the scene starts. A death does not replay it: PlayerDeath puts the
/// Pepper back at its respawn point. Everything is wired in the Inspector; the Pepper is
/// moved as a kinematic body, as on the way out (LevelExit), so the animator plays the jump
/// and the fall from its velocity.
/// </summary>
public class LevelEntrance : MonoBehaviour
{
    [Serializable]
    public class PropMove
    {
        [Tooltip("The prop that moves: the truck, a puff of exhaust.")]
        public Transform target;
        [Tooltip("How far it goes, in world units.")]
        public Vector2 travel;
        [Tooltip("Seconds after the scene starts.")]
        public float delay;
        public float time = 2f;
        [Tooltip("On: starts slow and keeps speeding up, like a vehicle pulling away. Off: eases " +
                 "in and out.")]
        public bool accelerate = true;
        [Tooltip("Switched off once it has arrived: a truck that has driven out of sight.")]
        public bool switchOffAfter = true;
    }

    [Header("The Pepper")]
    [SerializeField] private PepperController player;
    [SerializeField] private PepperCombat combat;
    [SerializeField] private PepperParry parry;
    [SerializeField] private HealthComponent playerHealth;
    [SerializeField] private Rigidbody2D playerBody;
    [Tooltip("Optional. Faded in as the Pepper comes forward, with Fade In on.")]
    [SerializeField] private SpriteRenderer playerSprite;

    [Header("The way in")]
    [Tooltip("Where the Pepper appears: inside the kitchen window, down in the crate.")]
    [SerializeField] private Transform from;
    [Tooltip("Its size at From against its own. Below 1 for somewhere further back, so it grows " +
             "as it comes forward - the way out of the kitchen played backwards.")]
    [Range(0.05f, 1f)]
    [SerializeField] private float fromScale = 1f;
    [Tooltip("Faded in from nothing as it comes forward.")]
    [SerializeField] private bool fadeIn;
    [Tooltip("Where it comes forward to before the hop: the window's sill, peeking over the " +
             "crate's rim. Empty: it stays at From.")]
    [SerializeField] private Transform stepOut;
    [Tooltip("A moment for the scene to settle before the Pepper moves.")]
    [SerializeField] private float startDelay = 0.3f;
    [SerializeField] private float comeTime = 0.6f;
    [Tooltip("Where the hop lands, where the level begins. Empty: no hop.")]
    [SerializeField] private Transform landOn;
    [Tooltip("How high the hop rises above where it starts.")]
    [SerializeField] private float hopHeight = 0.5f;
    [SerializeField] private float hopTime = 0.45f;
    [Tooltip("Whole turns the Pepper's picture makes forward on the hop: a tumble out of a bag. " +
             "0: none. Needs Player Sprite.")]
    [SerializeField] private float hopTurns;
    [Tooltip("A moment on its feet before the controls come back.")]
    [SerializeField] private float settleTime = 0.15f;

    [Header("Props")]
    [Tooltip("Things that move as the level starts, each on its own: the truck driving away.")]
    [SerializeField] private PropMove[] props = Array.Empty<PropMove>();

    [Header("Events")]
    [Tooltip("The scene has started and the controls are not yet the player's. The sounds of " +
             "the place go here: the truck's engine.")]
    [SerializeField] private UnityEvent onStarted = new UnityEvent();
    [Tooltip("The hop has landed.")]
    [SerializeField] private UnityEvent onLanded = new UnityEvent();
    [Tooltip("The controls are back.")]
    [SerializeField] private UnityEvent onFinished = new UnityEvent();

    public UnityEvent OnStarted => onStarted;
    public UnityEvent OnLanded => onLanded;
    public UnityEvent OnFinished => onFinished;

    public bool IsEntering { get; private set; }

    // The picture while it tumbles, and how it was before, to put back if cut short
    private Transform tumbling;
    private Quaternion tumbleRest;

    // While entering, nothing hurts the Pepper: it cannot dodge yet
    private bool AbsorbEverything(Vector2 source) => true;

    private void Awake()
    {
        if (player == null) Debug.LogError($"[LevelEntrance] player is not assigned on '{name}'; the Pepper starts where it stands.", this);
        if (playerBody == null) Debug.LogError($"[LevelEntrance] playerBody is not assigned on '{name}'; the Pepper starts where it stands.", this);
    }

    // Start, not Awake: by now every Awake has run, so the controller and the body are ready to
    // be taken over, and no Update has moved the Pepper yet
    private void Start()
    {
        foreach (PropMove prop in props)
        {
            if (prop != null && prop.target != null) StartCoroutine(Move(prop));
        }

        if (player != null && playerBody != null) StartCoroutine(EnterRoutine());
    }

    private void OnDisable()
    {
        if (IsEntering && playerHealth != null) playerHealth.DamageAbsorber -= AbsorbEverything;
        if (tumbling != null)
        {
            tumbling.localRotation = tumbleRest;
            tumbling = null;
        }
    }

    private IEnumerator EnterRoutine()
    {
        IsEntering = true;
        TakeControl();
        onStarted.Invoke();

        Transform body = player.transform;
        Vector2 start = from != null ? (Vector2)from.position : playerBody.position;
        Vector2 stepTo = stepOut != null ? (Vector2)stepOut.position : start;

        // Moved now, transform and body both, so not even one frame shows it at the spawn
        body.position = new Vector3(start.x, start.y, body.position.z);
        playerBody.position = start;
        if (landOn != null) player.FaceTowards(landOn.position.x);

        // Taken after the facing: the sign of x is the facing, and it is kept
        Vector3 restScale = body.localScale;
        Color restColour = playerSprite != null ? playerSprite.color : Color.white;
        body.localScale = restScale * fromScale;
        if (fadeIn && playerSprite != null) playerSprite.color = WithAlpha(restColour, 0f);

        if (startDelay > 0f) yield return new WaitForSeconds(startDelay);

        for (float t = 0f; t < comeTime; t += Time.deltaTime)
        {
            float k = t / comeTime;
            float eased = k * k * (3f - 2f * k);
            body.localScale = restScale * Mathf.Lerp(fromScale, 1f, eased);
            playerBody.position = Vector2.Lerp(start, stepTo, eased);
            if (fadeIn && playerSprite != null) playerSprite.color = WithAlpha(restColour, restColour.a * eased);
            yield return null;
        }

        body.localScale = restScale;
        playerBody.position = stepTo;
        if (playerSprite != null) playerSprite.color = restColour;

        if (landOn != null)
        {
            // One physics step so the body is at stepTo before the arc starts from it
            yield return new WaitForFixedUpdate();
            if (hopTurns != 0f && playerSprite != null) StartCoroutine(Tumble(playerSprite.transform, hopTurns, hopTime));
            yield return KinematicHop.Hop(playerBody, playerBody.position, landOn.position, hopHeight, hopTime);
        }
        onLanded.Invoke();

        if (settleTime > 0f) yield return new WaitForSeconds(settleTime);

        GiveControlBack();
        IsEntering = false;
        onFinished.Invoke();
    }

    /// <summary>As on the way out: everything cancelled, then switched off.</summary>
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

    private void GiveControlBack()
    {
        playerBody.bodyType = RigidbodyType2D.Dynamic;
        playerBody.linearVelocity = Vector2.zero;

        if (playerHealth != null) playerHealth.DamageAbsorber -= AbsorbEverything;

        player.enabled = true;
        if (combat != null) combat.enabled = true;
        if (parry != null) parry.enabled = true;
    }

    /// <summary>
    /// The picture turns over forward, evenly, for as long as the hop lasts, then is put back
    /// as it was. Forward is clockwise: the Pepper faces the way it hops, and facing left
    /// mirrors the whole Pepper, the turn with it.
    /// </summary>
    private IEnumerator Tumble(Transform picture, float turns, float time)
    {
        tumbling = picture;
        tumbleRest = picture.localRotation;
        time = Mathf.Max(0.05f, time);
        for (float t = 0f; t < time; t += Time.deltaTime)
        {
            picture.localRotation = tumbleRest * Quaternion.Euler(0f, 0f, -360f * turns * (t / time));
            yield return null;
        }
        picture.localRotation = tumbleRest;
        tumbling = null;
    }

    private static IEnumerator Move(PropMove prop)
    {
        if (prop.delay > 0f) yield return new WaitForSeconds(prop.delay);

        Vector3 start = prop.target.position;
        Vector3 end = start + (Vector3)prop.travel;
        float time = Mathf.Max(0.01f, prop.time);

        for (float t = 0f; t < time; t += Time.deltaTime)
        {
            float k = t / time;
            float eased = prop.accelerate ? k * k : k * k * (3f - 2f * k);
            prop.target.position = Vector3.Lerp(start, end, eased);
            yield return null;
        }

        prop.target.position = end;
        if (prop.switchOffAfter) prop.target.gameObject.SetActive(false);
    }

    private static Color WithAlpha(Color colour, float alpha) => new Color(colour.r, colour.g, colour.b, alpha);

    private void OnDrawGizmosSelected()
    {
        Gizmos.color = new Color(0.5f, 0.85f, 1f, 0.9f);
        if (from != null) Gizmos.DrawWireSphere(from.position, 0.1f);
        if (stepOut != null) Gizmos.DrawWireSphere(stepOut.position, 0.1f);
        if (landOn != null) Gizmos.DrawWireSphere(landOn.position, 0.12f);
        foreach (PropMove prop in props)
        {
            if (prop == null || prop.target == null) continue;
            Gizmos.DrawLine(prop.target.position, prop.target.position + (Vector3)prop.travel);
        }
    }
}
