using UnityEngine;

/// <summary>
/// Every sound in the game, in one place, with one slot per sound.
///
/// It wires itself to the player by subscribing to events the gameplay scripts already
/// raise, so adding a sound is filling in a field rather than editing code. A level's own
/// objects are in the scene, so their events call the public Play methods, wired in the
/// Inspector - the kitchen's are written by Tools/level1/build_scene.py. Prefabs cannot point
/// at a scene object, so enemies will call the same methods from code.
///
/// Things that make noise on their own, like the kitchen's hazards, pass themselves along
/// and fade with distance from the listener: three burners going all the time are only
/// heard when the Pepper is near them.
///
/// FMOD: each <see cref="GameSound"/> carries an event-path field alongside its clip. When
/// the integration is installed, fill those in and change the private Play only - the
/// Inspector layout and every call site stay as they are.
/// </summary>
public class AudioManager : MonoBehaviour
{
    [Header("Output")]
    [Tooltip("One source is enough: PlayOneShot mixes overlapping sounds on it.")]
    [SerializeField] private AudioSource sfxSource;
    [SerializeField] private AudioSource musicSource;
    [Range(0f, 1f)]
    [SerializeField] private float masterVolume = 1f;

    [Header("Player - Movement")]
    [SerializeField] private GameSound jump = new GameSound();
    [SerializeField] private GameSound land = new GameSound();
    [SerializeField] private GameSound dash = new GameSound();
    [SerializeField] private GameSound wallJump = new GameSound();
    [Tooltip("The catch - hands hitting the lip of a ledge.")]
    [SerializeField] private GameSound ledgeGrab = new GameSound();
    [Tooltip("Pulling up over it. The drop off a ledge is silent on purpose.")]
    [SerializeField] private GameSound ledgeClimb = new GameSound();
    [Tooltip("Not called yet - there is no footstep trigger on the walk cycle so far.")]
    [SerializeField] private GameSound footstep = new GameSound();

    [Header("Player - Combat")]
    [SerializeField] private GameSound attackSwing = new GameSound();
    [SerializeField] private GameSound attackHit = new GameSound();
    [SerializeField] private GameSound parrySuccess = new GameSound();
    [SerializeField] private GameSound parryWhiff = new GameSound();

    [Header("Player - State")]
    [SerializeField] private GameSound playerHurt = new GameSound();
    [SerializeField] private GameSound playerDeathSound = new GameSound();
    [SerializeField] private GameSound respawn = new GameSound();
    [SerializeField] private GameSound heal = new GameSound();

    [Header("Enemy")]
    [SerializeField] private GameSound enemyAlert = new GameSound();
    [SerializeField] private GameSound enemyAttack = new GameSound();
    [SerializeField] private GameSound enemyHurt = new GameSound();
    [SerializeField] private GameSound enemyDeathSound = new GameSound();

    [Header("World")]
    [SerializeField] private GameSound pickupResource = new GameSound();
    [SerializeField] private GameSound pickupHealth = new GameSound();
    [SerializeField] private GameSound checkpointActivate = new GameSound();

    [Header("Kitchen")]
    [Tooltip("The knife's tell: it trembles, raised, before it falls.")]
    [SerializeField] private GameSound knifeWobble = new GameSound();
    [SerializeField] private GameSound knifeChop = new GameSound();
    [Tooltip("A burner's tell: the blue sputter before the flame.")]
    [SerializeField] private GameSound burnerSputter = new GameSound();
    [Tooltip("The flame catching. It burns for 1.2 s after.")]
    [SerializeField] private GameSound burnerIgnite = new GameSound();
    [Tooltip("The steam pot's tell: the lid rattling.")]
    [SerializeField] private GameSound steamRattle = new GameSound();
    [Tooltip("Every burst, whether the Pepper rides it or not.")]
    [SerializeField] private GameSound steamBurst = new GameSound();
    [SerializeField] private GameSound spongeBounce = new GameSound();
    [Tooltip("The drop leaving the tap.")]
    [SerializeField] private GameSound dripFall = new GameSound();
    [Tooltip("The drop landing on the bowl.")]
    [SerializeField] private GameSound dripSplash = new GameSound();
    [SerializeField] private GameSound fallInWater = new GameSound();
    [SerializeField] private GameSound latchPulled = new GameSound();
    [Tooltip("The window swinging open and the garden coming in: a creak, then birdsong.")]
    [SerializeField] private GameSound windowOpened = new GameSound();
    [Tooltip("A seed, counted apart from the gems.")]
    [SerializeField] private GameSound seedPickup = new GameSound();
    [SerializeField] private GameSound sprout = new GameSound();
    [Tooltip("The sting as the Pepper reaches the way out.")]
    [SerializeField] private GameSound levelComplete = new GameSound();

    [Header("Street")]
    [Tooltip("A shoe's tell: the weight shifting, a scuff, as its shadow grows on the pavement.")]
    [SerializeField] private GameSound shoeShift = new GameSound();
    [SerializeField] private GameSound shoeStomp = new GameSound();
    [Tooltip("The bike's tell: its bell, from down the side street.")]
    [SerializeField] private GameSound bikeBell = new GameSound();
    [Tooltip("The bike going by: a whirr and the tyres on the wet road.")]
    [SerializeField] private GameSound bikePass = new GameSound();
    [Tooltip("The car's tell: the engine coming closer as the headlights grow.")]
    [SerializeField] private GameSound carApproach = new GameSound();
    [SerializeField] private GameSound carPass = new GameSound();
    [Tooltip("The greengrocer's scale springing back.")]
    [SerializeField] private GameSound scaleBounce = new GameSound();

    [Header("Field")]
    [Tooltip("An apple's tell: its stalk creaking as it wobbles.")]
    [SerializeField] private GameSound appleWobble = new GameSound();
    [Tooltip("The apple hitting the ground.")]
    [SerializeField] private GameSound appleFall = new GameSound();
    [Tooltip("The bees' tell: the hive's hum rising as they crowd the doorway.")]
    [SerializeField] private GameSound beesGather = new GameSound();
    [Tooltip("The bees pouring down to the clover.")]
    [SerializeField] private GameSound beesSwarm = new GameSound();
    [Tooltip("The sprinkler's tell: it spits and gurgles.")]
    [SerializeField] private GameSound sprinklerSputter = new GameSound();
    [SerializeField] private GameSound sprinklerJet = new GameSound();

    [Header("UI")]
    [SerializeField] private GameSound uiMove = new GameSound();
    [SerializeField] private GameSound uiConfirm = new GameSound();
    [SerializeField] private GameSound uiCancel = new GameSound();

    [Header("Music")]
    [SerializeField] private GameSound levelMusic = new GameSound();
    [SerializeField] private bool playMusicOnStart = true;

    [Header("Ambience")]
    [Tooltip("The room under everything else - extractor hum, a pan on the boil, the fridge. " +
             "Its own source, so it holds while music starts, stops or changes track.")]
    [SerializeField] private GameSound ambience = new GameSound();
    [SerializeField] private AudioSource ambienceSource;
    [SerializeField] private bool playAmbienceOnStart = true;

    [Header("Distance")]
    [Tooltip("What hears the world: the camera. A sound played at a place fades with its " +
             "distance from this. Left empty, everything plays at full volume.")]
    [SerializeField] private Transform listener;
    [Tooltip("Closer than this, full volume. About half the screen's width.")]
    [SerializeField] private float fullVolumeDistance = 4f;
    [Tooltip("Further than this, silent. A hazard just off screen is still faintly heard, " +
             "so its rhythm can be read before it comes into view.")]
    [SerializeField] private float silentDistance = 10f;

    [Header("Player Hookup")]
    [Tooltip("Assigned once on the scene's player. Everything under Player above wires itself from these.")]
    [SerializeField] private HealthComponent playerHealth;
    [SerializeField] private PepperController playerController;
    [SerializeField] private PepperCombat playerCombat;
    [SerializeField] private PepperParry playerParry;
    [SerializeField] private PlayerDeath playerDeath;
    [SerializeField] private ResourceCounter playerResources;
    [Tooltip("Optional. A level's own pickups, counted apart from the gems: the kitchen's seeds.")]
    [SerializeField] private ResourceCounter questItems;

    private void OnEnable()
    {
        if (playerController != null)
        {
            playerController.OnJumped += PlayJump;
            playerController.OnLanded += HandleLanded;
            playerController.OnDashed += PlayDash;
            playerController.OnWallJumped += PlayWallJump;
            playerController.OnLedgeGrabbed += PlayLedgeGrab;
            playerController.OnLedgeClimbed += PlayLedgeClimb;
        }

        if (playerCombat != null)
        {
            playerCombat.OnAttackStarted += PlayAttackSwing;
            playerCombat.OnAttackHit += PlayAttackHit;
        }

        if (playerParry != null)
        {
            playerParry.OnParrySuccess += PlayParrySuccess;
            playerParry.OnParryWhiffed += PlayParryWhiff;
        }

        if (playerHealth != null)
        {
            playerHealth.OnDamaged += HandlePlayerDamaged;
            playerHealth.OnHealed += HandlePlayerHealed;
            playerHealth.OnDied += PlayPlayerDeath;
        }

        if (playerDeath != null) playerDeath.OnRespawned += PlayRespawn;
        if (playerResources != null) playerResources.OnAmountChanged += HandleResourcesChanged;
        if (questItems != null) questItems.OnAmountChanged += HandleQuestItemsChanged;
    }

    private void OnDisable()
    {
        if (playerController != null)
        {
            playerController.OnJumped -= PlayJump;
            playerController.OnLanded -= HandleLanded;
            playerController.OnDashed -= PlayDash;
            playerController.OnWallJumped -= PlayWallJump;
            playerController.OnLedgeGrabbed -= PlayLedgeGrab;
            playerController.OnLedgeClimbed -= PlayLedgeClimb;
        }

        if (playerCombat != null)
        {
            playerCombat.OnAttackStarted -= PlayAttackSwing;
            playerCombat.OnAttackHit -= PlayAttackHit;
        }

        if (playerParry != null)
        {
            playerParry.OnParrySuccess -= PlayParrySuccess;
            playerParry.OnParryWhiffed -= PlayParryWhiff;
        }

        if (playerHealth != null)
        {
            playerHealth.OnDamaged -= HandlePlayerDamaged;
            playerHealth.OnHealed -= HandlePlayerHealed;
            playerHealth.OnDied -= PlayPlayerDeath;
        }

        if (playerDeath != null) playerDeath.OnRespawned -= PlayRespawn;
        if (playerResources != null) playerResources.OnAmountChanged -= HandleResourcesChanged;
        if (questItems != null) questItems.OnAmountChanged -= HandleQuestItemsChanged;
    }

    private void Start()
    {
        if (playMusicOnStart) PlayMusic(levelMusic);
        if (playAmbienceOnStart) PlayAmbience(ambience);
    }

    // --- player, wired above -------------------------------------------------

    public void PlayJump() => Play(jump);
    public void PlayLand() => Play(land);
    private void HandleLanded(float fallSpeed) => PlayLand();
    public void PlayDash() => Play(dash);
    public void PlayWallJump() => Play(wallJump);
    public void PlayLedgeGrab() => Play(ledgeGrab);
    public void PlayLedgeClimb() => Play(ledgeClimb);
    public void PlayFootstep() => Play(footstep);

    public void PlayAttackSwing() => Play(attackSwing);
    public void PlayAttackHit() => Play(attackHit);
    public void PlayParrySuccess() => Play(parrySuccess);
    public void PlayParryWhiff() => Play(parryWhiff);

    public void PlayRespawn() => Play(respawn);
    public void PlayHeal() => Play(heal);

    private void HandlePlayerDamaged(Vector2 sourcePosition) => Play(playerHurt);
    private void HandlePlayerHealed(int amount) => PlayHeal();
    private void PlayPlayerDeath() => Play(playerDeathSound);
    private void HandleResourcesChanged(int amount) => Play(pickupResource);
    private void HandleQuestItemsChanged(int amount) => Play(seedPickup);

    // --- called from elsewhere -----------------------------------------------

    public void PlayEnemyAlert() => Play(enemyAlert);
    public void PlayEnemyAttack() => Play(enemyAttack);
    public void PlayEnemyHurt() => Play(enemyHurt);
    public void PlayEnemyDeath() => Play(enemyDeathSound);

    public void PlayPickupHealth() => Play(pickupHealth);
    public void PlayCheckpoint() => Play(checkpointActivate);

    // --- the kitchen, wired from each object's events in the Inspector ---------
    // Each takes the object making the sound, so it fades with distance from the listener.

    public void PlayKnifeWobble(Transform at) => PlayAt(knifeWobble, at);
    public void PlayKnifeChop(Transform at) => PlayAt(knifeChop, at);
    public void PlayBurnerSputter(Transform at) => PlayAt(burnerSputter, at);
    public void PlayBurnerIgnite(Transform at) => PlayAt(burnerIgnite, at);
    public void PlaySteamRattle(Transform at) => PlayAt(steamRattle, at);
    public void PlaySteamBurst(Transform at) => PlayAt(steamBurst, at);
    public void PlaySpongeBounce(Transform at) => PlayAt(spongeBounce, at);
    public void PlayDripFall(Transform at) => PlayAt(dripFall, at);
    public void PlayDripSplash(Transform at) => PlayAt(dripSplash, at);
    public void PlayFallInWater(Transform at) => PlayAt(fallInWater, at);
    public void PlayLatchPulled(Transform at) => PlayAt(latchPulled, at);
    public void PlayWindowOpened(Transform at) => PlayAt(windowOpened, at);
    public void PlaySprout(Transform at) => PlayAt(sprout, at);
    public void PlayLevelComplete() => Play(levelComplete);

    public void PlayShoeShift(Transform at) => PlayAt(shoeShift, at);
    public void PlayShoeStomp(Transform at) => PlayAt(shoeStomp, at);
    public void PlayBikeBell(Transform at) => PlayAt(bikeBell, at);
    public void PlayBikePass(Transform at) => PlayAt(bikePass, at);
    public void PlayCarApproach(Transform at) => PlayAt(carApproach, at);
    public void PlayCarPass(Transform at) => PlayAt(carPass, at);
    public void PlayScaleBounce(Transform at) => PlayAt(scaleBounce, at);

    public void PlayAppleWobble(Transform at) => PlayAt(appleWobble, at);
    public void PlayAppleFall(Transform at) => PlayAt(appleFall, at);
    public void PlayBeesGather(Transform at) => PlayAt(beesGather, at);
    public void PlayBeesSwarm(Transform at) => PlayAt(beesSwarm, at);
    public void PlaySprinklerSputter(Transform at) => PlayAt(sprinklerSputter, at);
    public void PlaySprinklerJet(Transform at) => PlayAt(sprinklerJet, at);

    public void PlayUIMove() => Play(uiMove);
    public void PlayUIConfirm() => Play(uiConfirm);
    public void PlayUICancel() => Play(uiCancel);

    // --- playback -------------------------------------------------------------

    public void Play(GameSound sound) => Play(sound, 1f, null);

    /// <summary>A sound made somewhere in the world: quieter the further it is from the listener.</summary>
    public void PlayAt(GameSound sound, Transform at)
    {
        if (at == null)
        {
            Play(sound);
            return;
        }
        Play(sound, DistanceVolume(at.position), at);
    }

    /// <summary>1 near the listener, easing to 0 at the silent distance. In the plane: the
    /// camera stands back from the level, and that depth is not distance.</summary>
    private float DistanceVolume(Vector3 position)
    {
        if (listener == null) return 1f;
        float distance = Vector2.Distance(listener.position, position);
        return 1f - Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(fullVolumeDistance, silentDistance, distance));
    }

    /// <summary>
    /// The single place sound actually leaves the game. Swapping to FMOD means adding one
    /// branch here, above the AudioSource path; FMOD's own 3D settings then do the fading:
    ///
    ///     if (!string.IsNullOrWhiteSpace(sound.fmodEvent))
    ///     {
    ///         FMODUnity.RuntimeManager.PlayOneShot(sound.fmodEvent, at != null ? at.position : transform.position);
    ///         return;
    ///     }
    /// </summary>
    private void Play(GameSound sound, float volumeScale, Transform at)
    {
        if (sound == null || sound.IsEmpty) return;          // an unfilled slot is not an error
        if (volumeScale <= 0.001f) return;                    // too far away to hear
        if (sfxSource == null || sound.clip == null) return;

        // PlayOneShot takes the source's current pitch, so this nudges anything already
        // ringing. Harmless for short effects and it avoids a pool of sources.
        sfxSource.pitch = sound.RandomPitch;
        sfxSource.PlayOneShot(sound.clip, sound.volume * volumeScale * masterVolume);
    }

    public void PlayMusic(GameSound music)
    {
        if (music == null || music.clip == null || musicSource == null) return;

        musicSource.clip = music.clip;
        musicSource.volume = music.volume * masterVolume;
        musicSource.loop = true;
        musicSource.Play();
    }

    public void StopMusic()
    {
        if (musicSource != null) musicSource.Stop();
    }

    /// <summary>
    /// The room's own loop, on a separate source from the music so the two are independent -
    /// a music cue starting or a track changing must not take the room with it.
    /// </summary>
    public void PlayAmbience(GameSound bed)
    {
        if (bed == null || bed.clip == null || ambienceSource == null) return;

        ambienceSource.clip = bed.clip;
        ambienceSource.volume = bed.volume * masterVolume;
        ambienceSource.loop = true;
        ambienceSource.Play();
    }

    public void StopAmbience()
    {
        if (ambienceSource != null) ambienceSource.Stop();
    }
}
