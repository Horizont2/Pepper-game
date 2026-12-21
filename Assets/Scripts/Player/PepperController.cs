using System.Collections;
using UnityEngine;

/// <summary>
/// Pepper movement: acceleration/deceleration, jump with the usual game-feel helpers
/// (coyote time, jump buffering, variable jump height) and a dash.
/// Does NOT drive animations - PepperAnimator owns those.
/// All component references are assigned in the Inspector, never looked up at runtime.
/// </summary>
[RequireComponent(typeof(Rigidbody2D))]
[RequireComponent(typeof(Collider2D))]
public class PepperController : MonoBehaviour
{
    [Header("References")]
    [SerializeField] private Rigidbody2D rb;
    [SerializeField] private Collider2D playerCollider;
    [SerializeField] private PepperCombat combat;
    [SerializeField] private PepperParry parry;
    [Tooltip("Needed for the dash to actually grant invulnerability, not just pass through bodies.")]
    [SerializeField] private HealthComponent health;
    [Tooltip("Optional. While it reports a reaction, movement input is ignored so a hit reads.")]
    [SerializeField] private HitFeedback hitFeedback;

    [Header("Movement Settings")]
    [SerializeField] private float moveSpeed = 10f;
    [SerializeField] private float acceleration = 13f;
    [SerializeField] private float deceleration = 16f;
    [SerializeField] private float frictionAmount = 0.2f;

    [Header("Jump Settings")]
    [SerializeField] private float jumpForce = 16f;
    [SerializeField] private float fallMultiplier = 2.5f;
    [SerializeField] private float lowJumpMultiplier = 2f;
    [SerializeField] private float jumpCooldown = 0.2f;
    [Tooltip("Terminal fall speed. Nothing capped the fall before, so gravity 3 and a 2.5x " +
             "fall multiplier compound to 44 units/s^2 and a two-unit drop already moves the " +
             "body further in one physics step than the ledge-grab probes are tall - the Pepper " +
             "would fall straight past a ledge it was holding into. It also keeps long drops " +
             "readable instead of a blur.")]
    [SerializeField] private float maxFallSpeed = 10f;

    [Header("AAA Polish (Game Feel)")]
    [Tooltip("Grace period after walking off a ledge where a jump still counts.")]
    [SerializeField] private float coyoteTime = 0.15f;
    [Tooltip("How long an early jump press is remembered before landing.")]
    [SerializeField] private float jumpBufferTime = 0.1f;
    [Tooltip("Vertical speed below which the jump counts as being at its peak.")]
    [SerializeField] private float apexThreshold = 2f;
    [Tooltip("Fraction of gravity that still applies at the peak. Lower means more hang time.")]
    [Range(0f, 1f)]
    [SerializeField] private float apexGravity = 0.55f;
    [Tooltip("Extra acceleration when reversing, so a turn is sharp instead of a slow slide.")]
    [SerializeField] private float turnAroundBoost = 2.2f;

    [Header("Ground Detection")]
    [SerializeField] private Transform groundCheck;
    [Tooltip("Keep it narrower than the body. Walls and floors share a layer, so a box wider " +
             "than the collider pokes into any wall the Pepper stands against and reports it " +
             "as floor - every press beside a wall became a fresh ground jump, and the wall " +
             "slide, wall jump and ledge grab, which all need the Pepper airborne, never ran.")]
    [SerializeField] private Vector2 groundCheckSize = new Vector2(0.1f, 0.1f);
    [SerializeField] private LayerMask groundLayer;

    [Header("Wall Movement")]
    [Tooltip("Empty child out in front at body height. It mirrors with the sprite, so one marker serves both sides.")]
    [SerializeField] private Transform wallCheck;
    [SerializeField] private Vector2 wallCheckSize = new Vector2(0.06f, 0.22f);
    [SerializeField] private LayerMask wallLayer;
    [Tooltip("Fall speed while sliding down a wall. The speed the body really moves at, " +
             "with gravity's own step already allowed for.")]
    [SerializeField] private float wallSlideSpeed = 1.5f;
    [Tooltip("How hard a fast fall is braked down to the slide speed, in units/s^2. Stopping " +
             "dead reads as hitting glue; braking over a few frames is the screech that sells the grip.")]
    [SerializeField] private float wallSlideGrip = 120f;
    [Tooltip("Pressing away has to be held this long before the Pepper lets go of the wall. " +
             "'Away, then jump' is the order most players press them in, and without the " +
             "grace the Pepper dropped off before the jump arrived.")]
    [SerializeField] private float wallStickTime = 0.15f;
    [Tooltip("Push away from the wall. X is the shove off it, Y the lift.")]
    [SerializeField] private Vector2 wallJumpForce = new Vector2(6f, 10f);
    [Tooltip("Movement input fully ignored right after a wall jump, or holding into the wall " +
             "cancels the shove before it has carried the Pepper anywhere.")]
    [SerializeField] private float wallJumpLockTime = 0.1f;
    [Tooltip("After the lock, air control comes back over this long rather than all at once. " +
             "Handing it back in a single frame yanked the arc round in mid-flight.")]
    [SerializeField] private float wallJumpControlRamp = 0.25f;
    [Tooltip("Grace period after leaving a wall where a wall jump still counts.")]
    [SerializeField] private float wallCoyoteTime = 0.12f;
    [Tooltip("How far below its last kick-off point the Pepper has to drop before that same " +
             "wall will hold it again. Without it one wall could be climbed alone, by kicking " +
             "off it and drifting back, over and over.")]
    [SerializeField] private float sameWallDrop = 0.1f;

    [Header("Ledge Grab")]
    [Tooltip("Empty child just above the head, in the same column as wallCheck. A wall at " +
             "the wall check with nothing here is a ledge.")]
    [SerializeField] private Transform ledgeCheck;
    [SerializeField] private Vector2 ledgeCheckSize = new Vector2(0.06f, 0.08f);
    [Tooltip("The push that carries the Pepper over the lip. X is forward, Y is the lift.")]
    [SerializeField] private Vector2 ledgeClimbForce = new Vector2(3f, 5.5f);
    [Tooltip("After letting go, how long before the same ledge can be caught again.")]
    [SerializeField] private float ledgeReleaseLock = 0.3f;

    [Header("Dash Settings")]
    [SerializeField] private float dashForce = 24f;
    [SerializeField] private float dashDuration = 0.15f;
    [SerializeField] private float dashCooldown = 1f;
    [Tooltip("The dash's i-frames outlast the dash by this much. The Pepper is still moving " +
             "when a dash ends, and without it a dash through a flame finished with the tail " +
             "of the body still in the fire - the dash was the right answer and it hurt anyway.")]
    [SerializeField] private float dashInvulnerabilityGrace = 0.1f;
    [SerializeField] private TrailRenderer dashTrail;
    [Tooltip("Layers the Pepper passes through while dashing - the dash i-frames.")]
    [SerializeField] private LayerMask dashIgnoreLayers;

    private float horizontalInput;
    private float coyoteTimeCounter;
    private float jumpBufferCounter;
    private float jumpCooldownTimer;
    private bool isFacingRight = true;

    private bool canDash = true;
    private bool jumpHeld;
    private float dashReadyTime;
    private float dashGraceUntil = float.NegativeInfinity;
    private LayerMask excludeLayersBeforeDash;

    // Captured once so a dash interrupted by death can be undone exactly. The dash zeroes
    // gravity and widens the collider's exclusions; dying mid-dash without restoring them
    // leaves the Pepper floating and phasing through enemies for the rest of the session.
    private float defaultGravityScale;
    private LayerMask defaultExcludeLayers;

    private float wallCoyoteCounter;
    private float wallJumpLockUntil = float.NegativeInfinity;
    private float ledgeLockUntil;

    // The wall being slid down, or last slid down: +1 on the right, -1 on the left. Kept
    // apart from the facing, because the facing is the first thing a press away changes -
    // a wall jump that read the facing during the coyote grace kicked back into the wall.
    private int wallSide;
    private float wallStickCounter;

    // The wall the last wall jump left and the height it left from. 0 once any other
    // footing - the ground, a ledge, the opposite wall - has been touched since.
    private int kickedOffSide;
    private float kickedOffHeight;

    // Sideways push held during a slide. The probe finds the wall a few pixels early, and a
    // slide that began there would hang in the air beside it with nothing pressing it flat.
    private const float WallHugSpeed = 1f;

    // Thrown by a launcher and still rising. Releasing jump does not cut a throw short:
    // the Pepper never jumped, so letting go of the button must not take height away.
    private bool isLaunched;

    // Read by PepperAnimator and other systems
    public bool IsDashing { get; private set; }
    public bool IsGrounded { get; private set; }
    public bool IsFacingRight => isFacingRight;
    private int FacingSign => isFacingRight ? 1 : -1;
    public bool IsTouchingWall { get; private set; }
    public bool IsWallSliding { get; private set; }

    /// <summary>Hanging off a ledge by the hands. Movement, gravity and the jump all defer to it.</summary>
    public bool IsLedgeHanging { get; private set; }

    /// <summary>Raised the moment a wall jump fires, for audio and effects.</summary>
    public event System.Action OnWallJumped;

    /// <summary>A normal jump left the ground.</summary>
    public event System.Action OnJumped;

    /// <summary>A dash started.</summary>
    public event System.Action OnDashed;

    /// <summary>Caught a ledge.</summary>
    public event System.Action OnLedgeGrabbed;

    /// <summary>Pulled up over a ledge rather than dropping off it.</summary>
    public event System.Action OnLedgeClimbed;

    /// <summary>Touched down after being airborne. Carries the downward speed on impact,
    /// so a gentle step off a kerb and a long drop can be told apart.</summary>
    public event System.Action<float> OnLanded;

    /// <summary>0 while the dash has just been spent, 1 when it is ready again. Drives the HUD slot.</summary>
    public float DashCooldownProgress
    {
        get
        {
            if (canDash) return 1f;

            float total = dashDuration + dashCooldown;
            if (total <= 0f) return 1f;

            return Mathf.Clamp01(1f - (dashReadyTime - Time.time) / total);
        }
    }

    private void Awake()
    {
        if (rb == null) Debug.LogError($"[PepperController] Rigidbody2D is not assigned on '{name}'.", this);
        if (playerCollider == null) Debug.LogError($"[PepperController] Collider2D is not assigned on '{name}'.", this);
        if (groundCheck == null) Debug.LogError($"[PepperController] groundCheck is not assigned on '{name}'.", this);

        if (rb != null) defaultGravityScale = rb.gravityScale;
        if (playerCollider != null) defaultExcludeLayers = playerCollider.excludeLayers;
    }

    /// <summary>
    /// Drop everything in progress and return to a clean standing state. Called on death so
    /// a half-finished dash cannot resume, or leave its gravity and collider changes behind.
    /// </summary>
    public void CancelActions()
    {
        StopAllCoroutines();

        IsDashing = false;
        IsWallSliding = false;
        IsTouchingWall = false;
        IsLedgeHanging = false;
        canDash = true;
        jumpBufferCounter = 0f;
        coyoteTimeCounter = 0f;
        wallCoyoteCounter = 0f;
        wallJumpLockUntil = float.NegativeInfinity;
        ledgeLockUntil = 0f;
        wallSide = 0;
        wallStickCounter = 0f;
        kickedOffSide = 0;
        isLaunched = false;
        jumpCooldownTimer = 0f;
        horizontalInput = 0f;
        dashGraceUntil = float.NegativeInfinity;

        if (rb != null) rb.gravityScale = defaultGravityScale;
        if (playerCollider != null) playerCollider.excludeLayers = defaultExcludeLayers;
        if (dashTrail != null) dashTrail.emitting = false;
    }

    /// <summary>
    /// Thrown by something in the world - a steam burst, a sponge. The velocity is set
    /// outright, and unlike a jump the rise is not cut short when jump is released. A zero
    /// x keeps the current sideways speed, so a straight-up throw can still be steered.
    /// Returns false when the throw did not take, so the thrower can try again.
    /// </summary>
    public bool Launch(Vector2 velocity)
    {
        // A dash owns the body until it ends. It is short, and the launcher tries again
        // while the Pepper is still on it or in it.
        if (IsDashing) return false;

        if (IsLedgeHanging) ReleaseLedge();
        IsWallSliding = false;

        float vx = !Mathf.Approximately(velocity.x, 0f) ? velocity.x : rb.linearVelocity.x;
        rb.linearVelocity = new Vector2(vx, velocity.y);
        isLaunched = true;

        // Spend the ground it was thrown from. The probe still touches the launcher for a
        // frame, and a jump press buffered on the way down would fire off it as a normal
        // jump and replace the throw with one two thirds the height.
        jumpBufferCounter = 0f;
        coyoteTimeCounter = 0f;
        jumpCooldownTimer = jumpCooldown;

        return true;
    }

    /// <summary>
    /// Put the Pepper somewhere else, standing still with nothing in progress. For a hazard
    /// that returns it to a safe spot; a death goes through PlayerDeath instead.
    /// </summary>
    public void PlaceAt(Vector2 position)
    {
        CancelActions();

        transform.position = position;
        rb.position = position;
        rb.linearVelocity = Vector2.zero;
    }

    private void OnEnable()
    {
        // excludeLayers only stops physical contact. Enemy attacks land through an
        // overlap query, which ignores it entirely, so without this the dash looked
        // like i-frames and granted none.
        if (health != null) health.DamageAbsorber += AbsorbWhileDashing;
    }

    private void OnDisable()
    {
        if (health != null) health.DamageAbsorber -= AbsorbWhileDashing;
    }

    private bool AbsorbWhileDashing(Vector2 sourcePosition) => IsDashing || Time.time < dashGraceUntil;

    /// <summary>Attacking or parrying both root the Pepper in place.</summary>
    private bool IsActionLocked =>
        (combat != null && combat.IsAttacking) || (parry != null && parry.IsBusy);

    private void Update()
    {
        // Polled here rather than in FixedUpdate: a physics step can run zero or several
        // times per frame, so reading a button there drops or repeats presses and the
        // variable jump height becomes frame-rate dependent.
        jumpHeld = Input.GetButton("Jump");

        if (IsDashing) return;

        bool locked = IsActionLocked;

        // The Pepper is rooted during a committed action, so movement input is ignored
        if (locked)
        {
            horizontalInput = 0f;
            jumpBufferCounter = 0f; // and a jump press must not queue up during it
        }
        else
        {
            HandleInput();
        }

        UpdateTimers();
        CheckEnvironment();

        // The hang owns the jump button - pulling up over the lip is what it is for - and
        // the facing has to stay into the wall, so the flip is skipped as well.
        if (IsLedgeHanging)
        {
            HandleLedgeHang();
            return;
        }

        // No jumping out of an attack or a parry
        if (!locked) HandleJump();

        FlipController();
    }

    private void FixedUpdate()
    {
        if (IsDashing) return;

        // The hang holds the body still. Movement and gravity would both pull it off.
        if (IsLedgeHanging)
        {
            rb.linearVelocity = Vector2.zero;
            return;
        }

        // Let a knockback carry. Driving movement through it would cancel the impulse on
        // the next physics step and taking a hit would not read at all.
        if (hitFeedback != null && hitFeedback.IsReacting)
        {
            ApplyBetterGravity();
            return;
        }

        // The slide owns the fall: brake it and skip the extra gravity, or the brake and
        // the fall multiplier fight each other and the slide stutters.
        if (IsWallSliding)
        {
            ApplyWallSlide();
            return;
        }

        // A grounded committed action kills horizontal speed entirely, which gives it weight
        if (IsActionLocked && IsGrounded)
        {
            rb.linearVelocity = new Vector2(0f, rb.linearVelocity.y);
        }
        else
        {
            HandleMovement();
            ApplyFriction();
        }

        ApplyBetterGravity();
    }

    private void HandleInput()
    {
        horizontalInput = Input.GetAxisRaw("Horizontal");

        if (Input.GetButtonDown("Jump"))
        {
            jumpBufferCounter = jumpBufferTime;
        }

        if (Input.GetButtonDown("Fire3") && canDash)
        {
            StartCoroutine(PerformDash());
        }
    }

    private void UpdateTimers()
    {
        jumpBufferCounter -= Time.deltaTime;
        jumpCooldownTimer -= Time.deltaTime;

        if (IsGrounded && jumpCooldownTimer <= 0f)
        {
            coyoteTimeCounter = coyoteTime;
        }
        else
        {
            coyoteTimeCounter -= Time.deltaTime;
        }

        // The same grace idea as coyote time, for leaving a wall
        if (IsWallSliding) wallCoyoteCounter = wallCoyoteTime;
        else wallCoyoteCounter -= Time.deltaTime;
    }

    private void CheckEnvironment()
    {
        bool wasGrounded = IsGrounded;
        float fallSpeed = Mathf.Max(0f, -rb.linearVelocity.y);

        IsGrounded = Physics2D.OverlapBox(groundCheck.position, groundCheckSize, 0f, groundLayer);

        // Edge-triggered, so landing fires once rather than every frame on the floor
        if (IsGrounded && !wasGrounded) OnLanded?.Invoke(fallSpeed);

        // Standing on anything is fresh footing: every wall may hold the Pepper again
        if (IsGrounded) kickedOffSide = 0;

        IsTouchingWall = wallCheck != null &&
                         Physics2D.OverlapBox(wallCheck.position, wallCheckSize, 0f, wallLayer);

        // Catching a ledge or starting a slide needs the player holding into the wall.
        // Without that test the Pepper sticks to every surface it brushes past in mid-air.
        bool holdingIntoWall = Mathf.Abs(horizontalInput) > 0.01f && (horizontalInput > 0f) == isFacingRight;

        // A ledge is wall at hand height with nothing directly above it. The two probes are
        // stacked bands rather than the whole-body wallCheck, so the lip always ends up at
        // the hands - reusing wallCheck would catch a ledge level with the knees.
        // Only while falling and holding into it, so brushing a wall on the way up does not
        // stick, and only once the release lock is up, or letting go would re-catch it.
        if (!IsLedgeHanging
            && IsTouchingWall
            && !IsGrounded
            && holdingIntoWall
            && rb.linearVelocity.y <= 0f
            && Time.time >= ledgeLockUntil
            && ledgeCheck != null
            && !Physics2D.OverlapBox(ledgeCheck.position, ledgeCheckSize, 0f, wallLayer)
            && Physics2D.OverlapBox(HandProbePosition, ledgeCheckSize, 0f, wallLayer))
        {
            BeginLedgeHang();
        }

        UpdateWallSlide(holdingIntoWall);
    }

    private void UpdateWallSlide(bool holdingIntoWall)
    {
        bool airborneOnWall = IsTouchingWall && !IsGrounded && !IsLedgeHanging;

        if (IsWallSliding)
        {
            // Once on, the wall holds without the stick pressed into it - having to keep
            // holding made the Pepper peel off the moment a thumb relaxed. Letting go is
            // deliberate: down, or away for longer than the first half of a wall jump takes.
            bool pressingAway = Mathf.Abs(horizontalInput) > 0.01f && !holdingIntoWall;
            wallStickCounter = pressingAway ? wallStickCounter - Time.deltaTime : wallStickTime;

            bool droppingOff = Input.GetAxisRaw("Vertical") < -0.5f;
            IsWallSliding = airborneOnWall && !droppingOff && wallStickCounter > 0f;
        }
        else
        {
            // Starting one does need the stick held into the wall, or the Pepper would
            // stick to every surface it so much as brushed past in mid-air.
            IsWallSliding = airborneOnWall && rb.linearVelocity.y < 0f && holdingIntoWall
                            && CanHoldWall(FacingSign);
            wallStickCounter = wallStickTime;
        }

        if (!IsWallSliding) return;

        wallSide = FacingSign;

        // A different wall from the one last kicked off is fresh footing as well. That is
        // what keeps a shaft climbable while a single wall is not.
        if (kickedOffSide != wallSide) kickedOffSide = 0;
    }

    /// <summary>
    /// The wall the Pepper last kicked off will not hold it again above the point it kicked
    /// from. Kicking up and drifting back would otherwise climb a single wall forever.
    /// </summary>
    private bool CanHoldWall(int side) =>
        side != kickedOffSide || rb.position.y < kickedOffHeight - sameWallDrop;

    private void ApplyWallSlide()
    {
        // Gravity adds its own step after this runs. The target leaves room for it, so the
        // speed the body actually moves at is wallSlideSpeed and not that plus one step.
        float gravityStep = Physics2D.gravity.y * rb.gravityScale * Time.fixedDeltaTime;
        float target = -wallSlideSpeed - gravityStep;

        float vy = rb.linearVelocity.y;
        if (vy < target) vy = Mathf.MoveTowards(vy, target, wallSlideGrip * Time.fixedDeltaTime);

        rb.linearVelocity = new Vector2(wallSide * WallHugSpeed, vy);
    }

    /// <summary>The band directly below the clear probe: where the lip has to be.</summary>
    private Vector2 HandProbePosition =>
        (Vector2)ledgeCheck.position + Vector2.down * ledgeCheckSize.y;

    private void BeginLedgeHang()
    {
        IsLedgeHanging = true;

        rb.linearVelocity = Vector2.zero;
        rb.gravityScale = 0f;

        // A ledge is footing. It gives back the dash the same way the ground does, or a
        // long climb would run the Pepper out of options halfway up - and it frees every wall.
        canDash = true;
        kickedOffSide = 0;
        jumpBufferCounter = 0f;

        OnLedgeGrabbed?.Invoke();
    }

    private void ReleaseLedge()
    {
        IsLedgeHanging = false;
        rb.gravityScale = defaultGravityScale;
        ledgeLockUntil = Time.time + ledgeReleaseLock;
    }

    /// <summary>Hanging: the only inputs that mean anything are up and over, or let go.</summary>
    private void HandleLedgeHang()
    {
        rb.linearVelocity = Vector2.zero;

        bool pullingAway = Mathf.Abs(horizontalInput) > 0.01f && (horizontalInput > 0f) != isFacingRight;

        if (Input.GetAxisRaw("Vertical") < -0.5f || pullingAway)
        {
            ReleaseLedge();
            return;
        }

        if (!Input.GetButtonDown("Jump")) return;

        ReleaseLedge();

        rb.linearVelocity = new Vector2((isFacingRight ? 1f : -1f) * ledgeClimbForce.x, ledgeClimbForce.y);
        isLaunched = false;

        // The same press was buffered by HandleInput a few lines ago. Left alone it would
        // spend itself again as a ground jump the moment the Pepper lands.
        jumpBufferCounter = 0f;
        coyoteTimeCounter = 0f;

        OnLedgeClimbed?.Invoke();
        OnJumped?.Invoke();
    }

    private void HandleMovement()
    {
        // Right after a wall jump the input is ignored. Otherwise holding back toward the
        // wall cancels the push before it has carried the Pepper anywhere.
        if (Time.time < wallJumpLockUntil) return;

        float control = WallJumpControl();

        float targetSpeed = horizontalInput * moveSpeed;
        float speedDifference = targetSpeed - rb.linearVelocity.x;
        float accelRate = (Mathf.Abs(targetSpeed) > 0.01f) ? acceleration : deceleration;

        // Changing direction has to fight the existing speed as well as build the new one,
        // so without a boost a turn feels like wading. This is the difference between a
        // character that pivots and one that slides. Not while control is still coming back
        // from a wall jump: the boost is exactly the yank the ramp is there to soften.
        bool isTurning = Mathf.Abs(targetSpeed) > 0.01f &&
                         Mathf.Abs(rb.linearVelocity.x) > 0.01f &&
                         Mathf.Sign(targetSpeed) != Mathf.Sign(rb.linearVelocity.x);

        if (isTurning && control >= 1f) accelRate *= turnAroundBoost;

        float movement = speedDifference * accelRate * control;
        rb.AddForce(movement * Vector2.right);
    }

    /// <summary>0 the moment the wall-jump lock lifts, rising to 1 over the ramp; 1 otherwise.</summary>
    private float WallJumpControl()
    {
        if (wallJumpControlRamp <= 0f || IsGrounded) return 1f;

        float sinceLock = Time.time - wallJumpLockUntil;
        return Mathf.Clamp01(sinceLock / wallJumpControlRamp);
    }

    private void ApplyFriction()
    {
        if (IsGrounded && Mathf.Abs(horizontalInput) < 0.01f)
        {
            float amount = Mathf.Min(Mathf.Abs(rb.linearVelocity.x), Mathf.Abs(frictionAmount));
            amount *= Mathf.Sign(rb.linearVelocity.x);
            rb.AddForce(Vector2.right * -amount, ForceMode2D.Impulse);
        }
    }

    private void HandleJump()
    {
        if (jumpBufferCounter <= 0f) return;

        // Off the ground and on, or just off, a wall: this is a wall jump. Checked first,
        // or the ground jump's coyote grace would swallow the press.
        if (!IsGrounded)
        {
            int side = WallJumpSide();
            if (side != 0)
            {
                PerformWallJump(side);
                return;
            }
        }

        if (coyoteTimeCounter > 0f && jumpCooldownTimer <= 0f)
        {
            rb.linearVelocity = new Vector2(rb.linearVelocity.x, 0f);
            rb.AddForce(Vector2.up * jumpForce, ForceMode2D.Impulse);
            isLaunched = false;

            jumpBufferCounter = 0f;
            coyoteTimeCounter = 0f;
            jumpCooldownTimer = jumpCooldown;

            OnJumped?.Invoke();
        }
    }

    /// <summary>Which wall an airborne jump press kicks off: +1 right, -1 left, 0 none.</summary>
    private int WallJumpSide()
    {
        if (IsWallSliding) return wallSide;

        // Against a wall without sliding on it yet - still rising along it, or not holding
        // into it. Waiting for the slide swallowed a press made on contact, and contact is
        // exactly when players press.
        if (IsTouchingWall && CanHoldWall(FacingSign)) return FacingSign;

        // Just left one. The side it was on, not the facing - the press away has turned that.
        if (wallCoyoteCounter > 0f) return wallSide;

        return 0;
    }

    private void PerformWallJump(int side)
    {
        float away = -side;

        // Raised before the turn below. The kick-off dust sits out in front of the Pepper,
        // and until the flip, in front is the wall it is kicking off.
        OnWallJumped?.Invoke();

        // Set the velocity outright rather than adding force: the push has to beat
        // whatever downward speed the slide had built up.
        rb.linearVelocity = new Vector2(away * wallJumpForce.x, wallJumpForce.y);
        isLaunched = false;

        // Turn to face the way the Pepper is now travelling
        if ((away > 0f) != isFacingRight) Flip();

        kickedOffSide = side;
        kickedOffHeight = rb.position.y;

        jumpBufferCounter = 0f;
        wallCoyoteCounter = 0f;
        coyoteTimeCounter = 0f;
        jumpCooldownTimer = jumpCooldown;
        wallJumpLockUntil = Time.time + wallJumpLockTime;
        IsWallSliding = false;
    }

    /// <summary>Fall faster than we rise, and cut the jump short when the button is released.</summary>
    private void ApplyBetterGravity()
    {
        // Hold back part of gravity near the top of the arc. That moment of hang is where
        // a player actually aims a jump, and it costs no height to give them.
        if (!IsGrounded && Mathf.Abs(rb.linearVelocity.y) < apexThreshold)
        {
            float heldBack = -Physics2D.gravity.y * rb.gravityScale * (1f - apexGravity);
            rb.linearVelocity += Vector2.up * heldBack * Time.fixedDeltaTime;
        }

        if (rb.linearVelocity.y < 0)
        {
            rb.linearVelocity += Vector2.up * Physics2D.gravity.y * (fallMultiplier - 1) * Time.fixedDeltaTime;

            // Past the top of a throw: from here on it is an ordinary fall
            isLaunched = false;
        }
        else if (rb.linearVelocity.y > 0 && !jumpHeld && !isLaunched)
        {
            rb.linearVelocity += Vector2.up * Physics2D.gravity.y * (lowJumpMultiplier - 1) * Time.fixedDeltaTime;
        }

        // Terminal velocity, applied last so it caps whatever the multipliers added. The
        // wall slide has its own, tighter cap and returns before reaching here.
        if (maxFallSpeed > 0f && rb.linearVelocity.y < -maxFallSpeed)
        {
            rb.linearVelocity = new Vector2(rb.linearVelocity.x, -maxFallSpeed);
        }
    }

    private void FlipController()
    {
        // The wall jump already set the facing; let it stand for the lock
        if (Time.time < wallJumpLockUntil) return;

        // A slide faces the wall. Pressing away on it spends the stick grace; it is not a turn,
        // and turning would swing the wall probe off the wall and drop the Pepper at once.
        if (IsWallSliding) return;

        if (horizontalInput > 0f && !isFacingRight) Flip();
        else if (horizontalInput < 0f && isFacingRight) Flip();
    }

    /// <summary>
    /// Turn to face a point, for scripted moments with the controls off - the level exit.
    /// Nothing changes when it is straight above or below.
    /// </summary>
    public void FaceTowards(float worldX)
    {
        float side = worldX - transform.position.x;
        if ((side > 0f && !isFacingRight) || (side < 0f && isFacingRight)) Flip();
    }

    private void Flip()
    {
        isFacingRight = !isFacingRight;
        Vector3 localScale = transform.localScale;
        localScale.x *= -1f;
        transform.localScale = localScale;
    }

    private IEnumerator PerformDash()
    {
        canDash = false;
        dashReadyTime = Time.time + dashDuration + dashCooldown;
        IsDashing = true;

        // Update stops checking the wall for the length of the dash, so a slide the dash
        // started from would otherwise stay switched on - and its dust with it.
        IsWallSliding = false;

        OnDashed?.Invoke();

        float originalGravity = rb.gravityScale;
        rb.gravityScale = 0f;

        // Dash where the stick is pointing, falling back to the facing when it is neutral.
        // Dashing backwards because the sprite had not turned yet feels like a bug.
        float dashDirection = Mathf.Abs(horizontalInput) > 0.01f
            ? Mathf.Sign(horizontalInput)
            : (isFacingRight ? 1f : -1f);

        if ((dashDirection > 0f) != isFacingRight) Flip();

        rb.linearVelocity = new Vector2(dashDirection * dashForce, 0f);

        if (dashTrail != null) dashTrail.emitting = true;

        // Pass through the configured layers for the duration of the dash (i-frames)
        excludeLayersBeforeDash = playerCollider.excludeLayers;
        playerCollider.excludeLayers = excludeLayersBeforeDash.value | dashIgnoreLayers.value;

        yield return new WaitForSeconds(dashDuration);

        if (dashTrail != null) dashTrail.emitting = false;

        playerCollider.excludeLayers = excludeLayersBeforeDash;

        rb.gravityScale = originalGravity;
        rb.linearVelocity = new Vector2(rb.linearVelocity.x * 0.5f, rb.linearVelocity.y);

        IsDashing = false;
        dashGraceUntil = Time.time + dashInvulnerabilityGrace;

        yield return new WaitForSeconds(dashCooldown);
        canDash = true;
    }

    private void OnDrawGizmosSelected()
    {
        if (groundCheck != null)
        {
            Gizmos.color = Color.green;
            Gizmos.DrawWireCube(groundCheck.position, groundCheckSize);
        }

        if (wallCheck != null)
        {
            Gizmos.color = Color.cyan;
            Gizmos.DrawWireCube(wallCheck.position, wallCheckSize);
        }

        if (ledgeCheck != null)
        {
            // Magenta must be clear and yellow must be solid for a ledge to be caught.
            // The pair has to straddle the lip, so place the marker just above the head.
            Gizmos.color = Color.magenta;
            Gizmos.DrawWireCube(ledgeCheck.position, ledgeCheckSize);
            Gizmos.color = Color.yellow;
            Gizmos.DrawWireCube(HandProbePosition, ledgeCheckSize);
        }
    }
}
