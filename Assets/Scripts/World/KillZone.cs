using UnityEngine;
using UnityEngine.Events;

/// <summary>
/// Water, and anything that works like it: falling in hurts and puts the Pepper back on
/// the last safe spot it passed, not at the checkpoint.
///
/// It is not a death on purpose. The sink is where the sponge is learned, and sending the
/// Pepper back a whole section for one missed bounce would teach nothing but to give up.
/// If the damage does kill it, PlayerDeath takes over as for any other death.
/// </summary>
[RequireComponent(typeof(Collider2D))]
public class KillZone : MonoBehaviour
{
    [Header("References")]
    [Tooltip("The Pepper. A scene object, so it is assigned per instance.")]
    [SerializeField] private PepperController player;
    [SerializeField] private HealthComponent playerHealth;
    [Tooltip("The trigger the Pepper falls into.")]
    [SerializeField] private Collider2D trigger;
    [Tooltip("The safe spots this zone puts the Pepper back on, in order along the level. " +
             "The first counts until the Pepper reaches another.")]
    [SerializeField] private HazardMarker[] markers;

    [Header("Penalty")]
    [SerializeField] private int damage = 20;

    [Header("Events")]
    [Tooltip("The Pepper fell in. The splash sound and effect.")]
    [SerializeField] private UnityEvent onFellIn = new UnityEvent();

    public UnityEvent OnFellIn => onFellIn;

    private HazardMarker current;

    private void Awake()
    {
        if (trigger != null && !trigger.isTrigger)
            Debug.LogWarning($"[KillZone] the collider on '{name}' is not a trigger; the Pepper will stand on it.", this);

        if (markers == null || markers.Length == 0)
            Debug.LogWarning($"[KillZone] '{name}' has no markers; the Pepper will only be hurt, not moved.", this);
        else
            current = markers[0];
    }

    private void OnEnable()
    {
        if (markers == null) return;
        foreach (HazardMarker marker in markers)
        {
            if (marker != null) marker.OnReached += HandleMarkerReached;
        }
    }

    private void OnDisable()
    {
        if (markers == null) return;
        foreach (HazardMarker marker in markers)
        {
            if (marker != null) marker.OnReached -= HandleMarkerReached;
        }
    }

    private void HandleMarkerReached(HazardMarker marker) => current = marker;

    private void OnTriggerEnter2D(Collider2D other)
    {
        if (player == null || other.gameObject != player.gameObject) return;

        onFellIn.Invoke();

        if (playerHealth != null)
        {
            playerHealth.TakeDamage(damage, transform.position);

            // Killed by it: the death plays where the Pepper fell, then the checkpoint
            if (!playerHealth.IsAlive) return;
        }

        // After the damage, so the knockback the hit set is thrown away with the rest of
        // the Pepper's speed and it lands on the marker standing still
        if (current != null) player.PlaceAt(current.RespawnPosition);
    }
}
