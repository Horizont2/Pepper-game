using System.Collections;
using UnityEngine;

/// <summary>
/// What a hit looks and feels like on the receiving end: a short colour flash, a knockback
/// impulse away from whoever landed it, and the long open stagger a parry earns.
/// Lives on the player as well as on enemies - taking a hit has to read on both sides, and
/// with no HUD yet this flash is the only sign the player gets that something landed.
///
/// While either reaction is running the AI must not steer, so it exposes
/// <see cref="IsReacting"/> for ToasterAI to check - the same pattern the player uses for
/// attacking, dashing and parrying. Without it the AI overwrites the velocity on the next
/// frame and the hit visually never happened.
/// </summary>
public class HitFeedback : MonoBehaviour
{
    [Header("References")]
    [SerializeField] private HealthComponent health;
    [SerializeField] private SpriteRenderer spriteRenderer;
    [SerializeField] private Rigidbody2D rb;
    [Tooltip("Optional. Set on the player so taking a hit shakes the camera, not just the sprite.")]
    [SerializeField] private GameFeelManager gameFeel;
    [Tooltip("Optional. Bits thrown off by a hit - pepper flesh on the Pepper, crumbs on " +
             "anything else. A flash and a shove say a hit happened; this says what was hit.")]
    [SerializeField] private DebrisBurst debris;
    [Tooltip("Optional. Played when health goes up. Taking a hit is loud and being patched " +
             "up was silent, which made a health pickup feel like it had not worked.")]
    [SerializeField] private SpriteSheetEffect healEffect;
    [SerializeField] private Color healColor = new Color(0.55f, 1f, 0.62f, 1f);
    [Tooltip("Optional. Plays Hurt Anim Name on it from the start on every hit: a flinch drawn " +
             "into the animal's frames. Empty, or the state missing, plays nothing.")]
    [SerializeField] private Animator animator;
    [SerializeField] private string hurtAnimName;

    [Header("Camera (only when gameFeel is set)")]
    [SerializeField] private float hitStopDuration = 0.04f;
    [SerializeField] private float shakeDuration = 0.18f;
    [SerializeField] private float shakeMagnitude = 0.22f;

    [Header("Flash")]
    [SerializeField] private Color flashColor = Color.white;
    [SerializeField] private float flashDuration = 0.08f;

    [Header("Knockback")]
    [SerializeField] private float knockbackForce = 5f;
    [Tooltip("Upward component, so the hit pops the target rather than sliding it along the floor.")]
    [SerializeField] private float knockbackLift = 2.5f;
    [SerializeField] private float knockbackDuration = 0.18f;

    [Header("Tell")]
    [Tooltip("Flashed while this character is winding up, or the moment it spots the player. " +
             "A swing with no visible tell can only be parried from memory.")]
    [SerializeField] private Color tellColor = new Color(1f, 0.74f, 0.16f, 1f);
    [Tooltip("Blinks per second at the start of the wind-up. A flat tint sits too close to " +
             "the art to be noticed in a fight; a pulse is what the eye actually catches.")]
    [SerializeField] private float tellPulsesPerSecond = 3.5f;
    [Tooltip("How much faster the blink is by the end of the wind-up. This is what turns the " +
             "tell from 'something is coming' into 'now' - the parry is pressed on the fastest " +
             "beat, which is a thing the player can learn rather than guess.")]
    [SerializeField] private float tellPulseRampUp = 2.6f;

    [Header("Stagger (parry reward)")]
    [Tooltip("Tint held for the whole stagger, so an open enemy is readable at a glance.")]
    [SerializeField] private Color staggerColor = new Color(1f, 0.85f, 0.4f, 1f);

    /// <summary>True while knockback or stagger is playing out. The AI stands down.</summary>
    public bool IsReacting => isKnockedBack || isStaggered;

    /// <summary>True only during a parry stagger - the window to punish.</summary>
    public bool IsStaggered => isStaggered;

    private bool isKnockedBack;
    private bool isStaggered;

    private Color originalColor = Color.white;
    private Coroutine flashRoutine;
    private Coroutine knockbackRoutine;
    private Coroutine staggerRoutine;
    private Coroutine tellRoutine;
    private int hurtAnimHash;

    private void Awake()
    {
        if (health == null) Debug.LogError($"[HitFeedback] health is not assigned on '{name}'.", this);
        if (spriteRenderer != null) originalColor = spriteRenderer.color;
        hurtAnimHash = AnimHash(animator, hurtAnimName, this);
    }

    /// <summary>
    /// The state's hash, or 0 if there is nothing to play. Animator.Play on a missing state
    /// fails silently, so a misspelt name is reported here, once.
    /// </summary>
    public static int AnimHash(Animator animator, string state, Object owner)
    {
        if (animator == null || string.IsNullOrEmpty(state)) return 0;
        int hash = Animator.StringToHash(state);
        if (animator.runtimeAnimatorController != null && animator.HasState(0, hash)) return hash;
        Debug.LogWarning($"[{owner.GetType().Name}] No state '{state}' on the Animator of '{owner.name}' " +
                         "(Base Layer). It will never play.", owner);
        return 0;
    }

    private void OnEnable()
    {
        if (health == null) return;

        health.OnDamaged += HandleDamaged;
        health.OnHealed += HandleHealed;
    }

    private void OnDisable()
    {
        // As on the AI: a disabled component keeps running its coroutines, so a knockback
        // or a tell started before death would go on writing to a corpse.
        StopAllCoroutines();
        flashRoutine = knockbackRoutine = staggerRoutine = tellRoutine = null;
        isKnockedBack = false;
        isStaggered = false;

        if (health == null) return;

        health.OnDamaged -= HandleDamaged;
        health.OnHealed -= HandleHealed;
    }

    private void HandleHealed(int amount)
    {
        if (healEffect != null)
        {
            healEffect.gameObject.SetActive(true);
            healEffect.Play();
        }

        if (spriteRenderer == null || isStaggered) return;

        // Reuses the flash, so a heal and a hit can never be on the sprite at once
        if (flashRoutine != null) StopCoroutine(flashRoutine);
        flashRoutine = StartCoroutine(FlashRoutine(healColor));
    }

    /// <summary>
    /// Hold this enemy open and defenceless. Called by PepperParry on a successful parry.
    /// </summary>
    public void Stagger(float duration)
    {
        if (duration <= 0f) return;

        if (staggerRoutine != null) StopCoroutine(staggerRoutine);
        staggerRoutine = StartCoroutine(StaggerRoutine(duration));
    }

    /// <summary>
    /// Hold the tell colour for a beat - a wind-up, or the moment the player is spotted.
    /// It is the difference between an attack the player can read and one they memorise.
    /// </summary>
    public void ShowTell(float duration)
    {
        if (duration <= 0f || spriteRenderer == null) return;

        if (tellRoutine != null) StopCoroutine(tellRoutine);
        tellRoutine = StartCoroutine(TellRoutine(duration));
    }

    private IEnumerator TellRoutine(float duration)
    {
        float elapsed = 0f;
        float phase = 0f;

        while (elapsed < duration)
        {
            // Accelerate toward the strike. The phase is integrated rather than derived
            // from elapsed time, because changing the rate of a PingPong on elapsed time
            // jumps the blink mid-cycle instead of speeding it up.
            float progress = duration > 0f ? Mathf.Clamp01(elapsed / duration) : 1f;
            phase += Mathf.Lerp(tellPulsesPerSecond, tellPulsesPerSecond * tellPulseRampUp, progress)
                     * Time.deltaTime;

            // A hit flash is the more urgent read and a stagger owns the sprite outright,
            // so the pulse stands aside for both instead of overwriting them every frame.
            // Lerping from originalColor rather than the live colour matters here: the tell
            // runs long enough that whatever happened to be on the sprite when it started
            // is not the colour to come back to.
            if (flashRoutine == null && !isStaggered)
            {
                spriteRenderer.color = Color.Lerp(originalColor, tellColor, Mathf.PingPong(phase * 2f, 1f));
            }

            elapsed += Time.deltaTime;
            yield return null;
        }

        if (flashRoutine == null && !isStaggered) spriteRenderer.color = originalColor;

        tellRoutine = null;
    }

    private void HandleDamaged(Vector2 sourcePosition)
    {
        Vector2 away = (Vector2)transform.position - sourcePosition;

        // Taking a hit should be as loud as landing one, and shoved the way it threw us
        if (gameFeel != null)
        {
            gameFeel.TriggerHitImpact(hitStopDuration, shakeDuration, shakeMagnitude, away);
        }

        // Thrown the same way the blow went, so the spray reads as coming off the impact
        if (debris != null) debris.Play(away);

        if (hurtAnimHash != 0) animator.Play(hurtAnimHash, 0, 0f);

        if (spriteRenderer != null && !isStaggered)
        {
            if (flashRoutine != null) StopCoroutine(flashRoutine);
            flashRoutine = StartCoroutine(FlashRoutine(flashColor));
        }

        if (rb != null)
        {
            if (knockbackRoutine != null) StopCoroutine(knockbackRoutine);
            knockbackRoutine = StartCoroutine(KnockbackRoutine(sourcePosition));
        }
    }

    private IEnumerator FlashRoutine(Color colour)
    {
        spriteRenderer.color = colour;

        // Unscaled, so the flash is still visible through the hit stop freeze -
        // which is exactly the frame the player is looking at
        yield return new WaitForSecondsRealtime(flashDuration);

        // A stagger may have started during the flash; do not stomp its tint
        if (!isStaggered) spriteRenderer.color = originalColor;

        flashRoutine = null;
    }

    private IEnumerator KnockbackRoutine(Vector2 sourcePosition)
    {
        isKnockedBack = true;

        float direction = Mathf.Sign(transform.position.x - sourcePosition.x);

        // A hit landed from exactly the same column still pushes somewhere
        if (Mathf.Approximately(direction, 0f)) direction = 1f;

        rb.linearVelocity = new Vector2(direction * knockbackForce, knockbackLift);

        yield return new WaitForSeconds(knockbackDuration);

        isKnockedBack = false;
        knockbackRoutine = null;
    }

    private IEnumerator StaggerRoutine(float duration)
    {
        isStaggered = true;

        if (spriteRenderer != null) spriteRenderer.color = staggerColor;

        // Drop any momentum - a staggered enemy stands still and takes it
        if (rb != null) rb.linearVelocity = new Vector2(0f, rb.linearVelocity.y);

        yield return new WaitForSeconds(duration);

        isStaggered = false;

        if (spriteRenderer != null) spriteRenderer.color = originalColor;

        staggerRoutine = null;
    }
}
