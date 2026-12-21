using System;
using UnityEngine;

/// <summary>
/// A safe spot beside a hazard: the counter edge before the sink, the top of the bowl.
/// Passing through it makes it the place a <see cref="KillZone"/> puts the Pepper back.
///
/// The marker only reports. The kill zone holds the list of its markers and listens to
/// them, so one marker never needs to know which hazard it serves.
/// </summary>
[RequireComponent(typeof(Collider2D))]
public class HazardMarker : MonoBehaviour
{
    [Header("References")]
    [Tooltip("The Pepper. A scene object, so it is assigned per instance.")]
    [SerializeField] private PepperController player;
    [Tooltip("The trigger the Pepper passes through. Sits on the standing surface.")]
    [SerializeField] private Collider2D trigger;

    /// <summary>Raised when the Pepper passes through.</summary>
    public event Action<HazardMarker> OnReached;

    /// <summary>Where the Pepper is put back: this object's position, a little above the
    /// surface so it drops onto its feet rather than appearing inside the floor.</summary>
    public Vector2 RespawnPosition => transform.position;

    private void Awake()
    {
        if (trigger != null && !trigger.isTrigger)
            Debug.LogWarning($"[HazardMarker] the collider on '{name}' is not a trigger; the Pepper will bump into it.", this);
    }

    private void OnTriggerEnter2D(Collider2D other)
    {
        if (player != null && other.gameObject == player.gameObject) OnReached?.Invoke(this);
    }

    private void OnDrawGizmos()
    {
        Gizmos.color = new Color(0.35f, 0.75f, 1f, 0.9f);
        Gizmos.DrawWireSphere(transform.position, 0.08f);
    }
}
