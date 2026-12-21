using System;
using UnityEngine;

/// <summary>
/// What the Pepper takes with it from one level to the next: its gems. A shared asset, like the
/// PlayerLocator, so both ends are assigned in the Inspector and nothing is looked up at runtime.
///
/// A level's way out hands the gem total over just before the next scene loads, and the gem
/// counter on the Player takes it as that scene starts. Health does not carry over: every level
/// starts at full health. The seeds stay with the level they were found in.
///
/// Nothing here is saved: a handed-over total lives only until it is taken, so a scene opened
/// on its own (in the editor, or a new game) starts with nothing carried.
/// </summary>
[CreateAssetMenu(menuName = "Paprica/Run Progress", fileName = "RunProgress")]
public class RunProgress : ScriptableObject
{
    [NonSerialized] private bool handedOver;
    [NonSerialized] private int gems;

    /// <summary>Called by the way out, just before the next scene loads.</summary>
    public void HandOver(int gemTotal)
    {
        gems = Mathf.Max(0, gemTotal);
        handedOver = true;
    }

    /// <summary>The gems handed over by the last level, or 0. Taking them clears them.</summary>
    public int TakeGems()
    {
        int taken = handedOver ? gems : 0;
        handedOver = false;
        gems = 0;
        return taken;
    }

#if UNITY_EDITOR
    // Domain reload is off when entering Play Mode, so an asset keeps its fields from one play
    // session to the next. A total handed over in one session must not turn up in the next.
    private void OnEnable() => UnityEditor.EditorApplication.playModeStateChanged += ClearOnPlay;
    private void OnDisable() => UnityEditor.EditorApplication.playModeStateChanged -= ClearOnPlay;

    private void ClearOnPlay(UnityEditor.PlayModeStateChange change)
    {
        if (change == UnityEditor.PlayModeStateChange.ExitingEditMode) TakeGems();
    }
#endif
}
