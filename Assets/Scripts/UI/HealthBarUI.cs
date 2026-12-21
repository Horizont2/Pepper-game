using UnityEngine;
using UnityEngine.UI;

/// <summary>
/// Drives one health bar from a <see cref="HealthComponent"/>. The same component serves
/// the player bar, a boss bar and a floating enemy bar - only the references differ.
///
/// Two fills rather than one: the front fill snaps toward the new value quickly, while the
/// delayed fill behind it waits a beat and then drains. That trailing red is what makes a
/// hit read as "that took a chunk" instead of the bar simply being shorter than before.
///
/// A fill can be a Filled image, which fills, or a Sliced one with rounded ends, which
/// keeps its ends by getting narrower instead: its right anchor moves in from the bar's
/// right edge. A sliced fill stretches across its bar (anchors 0 to 1, no offsets).
/// </summary>
public class HealthBarUI : MonoBehaviour
{
    [Header("References")]
    [Tooltip("Left empty for a boss bar, which is given its target when the fight starts.")]
    [SerializeField] private HealthComponent target;
    [Tooltip("Filled: its Fill Amount moves. Sliced: it narrows from the right.")]
    [SerializeField] private Image fill;
    [Tooltip("Optional trailing fill behind the main one. Drives the chip-damage effect. Filled or sliced, as the fill.")]
    [SerializeField] private Image delayedFill;
    [Tooltip("Optional. Shown and hidden with the target - used by the boss bar.")]
    [SerializeField] private GameObject root;

    [Header("Behaviour")]
    [SerializeField] private float fillSpeed = 10f;
    [SerializeField] private float delayedFillSpeed = 1.5f;
    [Tooltip("How long the trailing fill holds before it starts to drain.")]
    [SerializeField] private float trailDelay = 0.35f;
    [Tooltip("Hide the whole bar once the target is dead. Used by the boss bar, not the player's.")]
    [SerializeField] private bool hideOnDeath;

    private float targetFraction = 1f;
    private float trailHoldUntil;
    private bool hasStarted;

    // What each fill shows now, and, for a sliced fill, where its right anchor sits at
    // empty and at full. Read in Awake, before anything has moved it.
    private float shownFill = 1f;
    private float shownDelayed = 1f;
    private Vector2 fillSpan;
    private Vector2 delayedSpan;

    private void Awake()
    {
        fillSpan = SpanOf(fill);
        delayedSpan = SpanOf(delayedFill);
    }

    private void OnEnable()
    {
        Subscribe(target);

        // Snapping here on the first pass would read the target before its own Awake has
        // necessarily run, so its health is still 0 and the bar starts empty. Every Awake
        // is done by the time Start runs, so the first snap waits for that.
        if (hasStarted) SnapToTarget();
    }

    private void Start()
    {
        hasStarted = true;
        SnapToTarget();
    }

    private void OnDisable()
    {
        Unsubscribe(target);
    }

    /// <summary>Point this bar at a different target - how a boss bar is handed its boss.</summary>
    public void SetTarget(HealthComponent newTarget)
    {
        Unsubscribe(target);
        target = newTarget;
        Subscribe(target);
        SnapToTarget();
    }

    private void Subscribe(HealthComponent h)
    {
        if (h == null) return;

        // Detach first. SnapToTarget can re-activate the root GameObject, which fires
        // OnEnable again from inside SetTarget - without this every handler would be
        // attached twice and each damage event would be processed twice.
        h.OnHealthChanged -= HandleHealthChanged;
        h.OnDied -= HandleDied;

        h.OnHealthChanged += HandleHealthChanged;
        h.OnDied += HandleDied;
    }

    private void Unsubscribe(HealthComponent h)
    {
        if (h == null) return;
        h.OnHealthChanged -= HandleHealthChanged;
        h.OnDied -= HandleDied;
    }

    /// <summary>Jump both fills to the current value, with no animation.</summary>
    private void SnapToTarget()
    {
        if (root != null) root.SetActive(target != null);

        targetFraction = target != null ? target.HealthFraction : 1f;

        shownFill = shownDelayed = targetFraction;
        Show(fill, shownFill, fillSpan);
        Show(delayedFill, shownDelayed, delayedSpan);
    }

    private void HandleHealthChanged(int current, int max)
    {
        targetFraction = max > 0 ? (float)current / max : 0f;
        trailHoldUntil = Time.unscaledTime + trailDelay;
    }

    private void HandleDied()
    {
        targetFraction = 0f;
        if (hideOnDeath && root != null) root.SetActive(false);
    }

    private void Update()
    {
        // Unscaled time throughout: the bar must keep animating during hit stop,
        // which is exactly when the player is looking at it.
        float dt = Time.unscaledDeltaTime;

        shownFill = Mathf.MoveTowards(shownFill, targetFraction, fillSpeed * dt);
        Show(fill, shownFill, fillSpan);

        if (Time.unscaledTime >= trailHoldUntil)
        {
            shownDelayed = Mathf.MoveTowards(shownDelayed, targetFraction, delayedFillSpeed * dt);
            Show(delayedFill, shownDelayed, delayedSpan);
        }
    }

    /// <summary>Where a sliced fill's right anchor sits when empty (x) and when full (y).</summary>
    private Vector2 SpanOf(Image image)
    {
        if (image == null || image.type == Image.Type.Filled) return Vector2.zero;

        RectTransform rect = image.rectTransform;
        if (rect.anchorMax.x - rect.anchorMin.x < 0.0001f)
            Debug.LogWarning($"[HealthBarUI] '{image.name}' is not Filled and does not stretch across its bar " +
                             "(anchors 0 to 1), so it cannot show health. Set its Image Type to Filled, or stretch it.", this);
        return new Vector2(rect.anchorMin.x, rect.anchorMax.x);
    }

    private static void Show(Image image, float fraction, Vector2 span)
    {
        if (image == null) return;

        if (image.type == Image.Type.Filled)
        {
            image.fillAmount = fraction;
            return;
        }

        // Only when it moved: every change to an anchor rebuilds the layout
        RectTransform rect = image.rectTransform;
        Vector2 max = rect.anchorMax;
        float x = Mathf.Lerp(span.x, span.y, fraction);
        if (Mathf.Approximately(max.x, x)) return;
        max.x = x;
        rect.anchorMax = max;
    }
}
