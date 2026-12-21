using UnityEngine;

/// <summary>
/// A place where the camera looks ahead on its own. While the Pepper stands in the trigger,
/// a second Cinemachine camera is switched on; it outranks the follow camera, so the brain
/// eases over to it, and back again once the Pepper leaves.
///
/// Used once in the kitchen: on the wall shelf by the last checkpoint, where the camera
/// slides right and shows the shut window - the first sight of the goal.
///
/// The camera is typed as a plain Behaviour, as on PlayerDeath, so this file needs no
/// Cinemachine reference. Leave it switched off in the scene; this owns it from then on.
/// </summary>
[RequireComponent(typeof(Collider2D))]
public class CameraRevealZone : MonoBehaviour
{
    [Tooltip("The Pepper. A scene object, so it is assigned per instance.")]
    [SerializeField] private PepperController player;
    [Tooltip("The trigger the Pepper stands in, on this object.")]
    [SerializeField] private Collider2D trigger;
    [Tooltip("The CinemachineCamera that frames the reveal, with a higher priority than the " +
             "follow camera. Switched off in the scene.")]
    [SerializeField] private Behaviour revealCamera;
    [Tooltip("How long the Pepper has to stay before the camera moves. Running straight " +
             "through should not swing the view away and back.")]
    [SerializeField] private float settleTime = 0.25f;

    private bool playerInside;
    private float insideSince;

    private void Awake()
    {
        if (revealCamera == null) Debug.LogWarning($"[CameraRevealZone] revealCamera is not assigned on '{name}'; nothing will happen.", this);
        else revealCamera.enabled = false;

        if (trigger != null && !trigger.isTrigger)
            Debug.LogWarning($"[CameraRevealZone] the collider on '{name}' is not a trigger; the Pepper will stand on it instead of in it.", this);
    }

    private void OnDisable()
    {
        playerInside = false;
        if (revealCamera != null) revealCamera.enabled = false;
    }

    private void Update()
    {
        if (revealCamera == null) return;

        bool show = playerInside && Time.time - insideSince >= settleTime;
        if (revealCamera.enabled != show) revealCamera.enabled = show;
    }

    private void OnTriggerEnter2D(Collider2D other)
    {
        if (!IsPlayer(other) || playerInside) return;

        playerInside = true;
        insideSince = Time.time;
    }

    private void OnTriggerExit2D(Collider2D other)
    {
        if (IsPlayer(other)) playerInside = false;
    }

    private bool IsPlayer(Collider2D other) => player != null && other.gameObject == player.gameObject;
}
