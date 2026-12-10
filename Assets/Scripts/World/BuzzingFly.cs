using UnityEngine;

/// <summary>
/// A fly hanging about one spot: over a cherry, round a bin, at the bottom of a pit.
///
/// It loops round where it was placed on two sine waves at rates that never line up, so the
/// path does not visibly repeat, with fast noise twitching on top - real flies do not fly
/// smooth curves, and a fly that does reads as a speck on a rail. Every fly picks its own
/// rates at startup, so a cluster of them never moves in step.
///
/// It bolts when the Pepper walks through it and drifts back once the Pepper has gone. That
/// is the whole point of putting life in a scene: the world noticing the player is in it.
/// The player comes from <see cref="PlayerLocator"/>, the same shared asset the enemies read,
/// so a fly dropped anywhere needs no wiring and nothing is searched for at runtime.
///
/// Scaled time, like the dust: a hit stop freezes the fly in the air along with everything
/// else. The wings are a SpriteSheetEffect, which runs unscaled, so they keep beating while
/// the body hangs - which is what a fly would do.
/// </summary>
public class BuzzingFly : MonoBehaviour
{
    [Header("References")]
    [SerializeField] private SpriteRenderer body;
    [Tooltip("Optional. Lets the fly scatter when the Pepper comes through. Without it the " +
             "fly ignores the player entirely.")]
    [SerializeField] private PlayerLocator playerLocator;

    [Header("Hover")]
    [Tooltip("How far it wanders from where it was placed, in world units.")]
    [SerializeField] private Vector2 range = new Vector2(0.32f, 0.18f);
    [Tooltip("Loops per second around the spot. Each fly takes its own rate off this.")]
    [SerializeField] private float speed = 0.55f;
    [Tooltip("Twitching on top of the loop, in world units.")]
    [SerializeField] private float jitter = 0.035f;
    [SerializeField] private float jitterSpeed = 9f;

    [Header("Scatter")]
    [Tooltip("How close the Pepper has to come before the fly takes off.")]
    [SerializeField] private float scatterRadius = 0.55f;
    [Tooltip("How far it bolts. Up and away - flies leave upward, never along the floor.")]
    [SerializeField] private float scatterDistance = 0.7f;
    [SerializeField] private float scatterSpeed = 4.5f;
    [Tooltip("How slowly it comes back. Much slower than it left, or it reads as a spring.")]
    [SerializeField] private float settleSpeed = 0.7f;

    private Vector2 home;
    private float rateX, rateY, phaseX, phaseY, seed;
    private Vector2 scatter;
    private float lastSmoothX;

    private void Awake()
    {
        if (body == null)
            Debug.LogWarning($"[BuzzingFly] body is not assigned on '{name}'; it will fly but never turn round.", this);

        home = transform.position;

        // Rates a ratio of roughly 1.7 apart. A whole-number ratio closes the loop into a
        // figure eight the eye picks up within seconds.
        rateX = speed * Random.Range(0.85f, 1.15f);
        rateY = rateX * Random.Range(1.55f, 1.85f);
        phaseX = Random.Range(0f, Mathf.PI * 2f);
        phaseY = Random.Range(0f, Mathf.PI * 2f);
        seed = Random.Range(0f, 100f);

        lastSmoothX = home.x;
    }

    private void Update()
    {
        float t = Time.time;

        Vector2 loop = new Vector2(
            Mathf.Sin(t * rateX * Mathf.PI * 2f + phaseX) * range.x,
            Mathf.Sin(t * rateY * Mathf.PI * 2f + phaseY) * range.y);

        UpdateScatter(home + loop);

        Vector2 smooth = home + loop + scatter;

        Vector2 buzz = new Vector2(
            Mathf.PerlinNoise(seed, t * jitterSpeed) * 2f - 1f,
            Mathf.PerlinNoise(seed + 17.3f, t * jitterSpeed) * 2f - 1f) * jitter;

        transform.position = smooth + buzz;

        // Facing follows the smooth path, not the twitch. The noise reverses several times
        // a second, and a fly flipping on every one of them strobes.
        float dx = smooth.x - lastSmoothX;
        if (body != null && Mathf.Abs(dx) > 0.0005f) body.flipX = dx < 0f;
        lastSmoothX = smooth.x;
    }

    private void UpdateScatter(Vector2 hovering)
    {
        Vector2 wanted = Vector2.zero;
        Transform player = playerLocator != null ? playerLocator.Current : null;

        if (player != null)
        {
            Vector2 away = hovering - (Vector2)player.position;
            float distance = away.magnitude;

            if (distance < scatterRadius)
            {
                Vector2 direction = distance > 0.001f ? away / distance : Vector2.up;

                // Never downward. With the Pepper a little above the fly, "away" points at
                // the floor, and a fly diving into the ground reads as one being swatted.
                direction.y = Mathf.Max(direction.y, 0f);
                wanted = (direction + Vector2.up * 0.8f).normalized * scatterDistance;
            }
        }

        // Fast going, slow coming back
        float rate = wanted.sqrMagnitude > scatter.sqrMagnitude ? scatterSpeed : settleSpeed;
        scatter = Vector2.MoveTowards(scatter, wanted, rate * Time.deltaTime);
    }

    private void OnDrawGizmosSelected()
    {
        Vector3 centre = Application.isPlaying ? (Vector3)home : transform.position;

        Gizmos.color = new Color(0.4f, 1f, 0.5f, 0.7f);
        Gizmos.DrawWireCube(centre, new Vector3(range.x * 2f, range.y * 2f, 0f));
        Gizmos.color = new Color(1f, 0.5f, 0.3f, 0.5f);
        Gizmos.DrawWireSphere(centre, scatterRadius);
    }
}
