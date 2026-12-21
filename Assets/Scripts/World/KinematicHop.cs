using System.Collections;
using UnityEngine;

/// <summary>
/// A scripted hop for a kinematic body, shared by the ways into and out of a level.
///
/// A ballistic arc from one point to another in exactly the given time, peaking the given
/// height above the start (or just over the target, if that is higher). Each physics step's
/// velocity is the one that lands the body on the arc's next point, so it ends exactly on the
/// target with nothing to snap, and an animator that reads the velocity plays the jump and the
/// fall by itself.
/// </summary>
public static class KinematicHop
{
    public static IEnumerator Hop(Rigidbody2D body, Vector2 from, Vector2 to, float height, float time)
    {
        time = Mathf.Max(0.05f, time);
        float dy = to.y - from.y;
        float apex = Mathf.Max(height, dy + 0.05f);

        // Rise to the apex, then come down to the target: solving both for the launch speed
        // and the gravity gives these two, with the target reached on the way down
        float vy = 2f * apex / time * (1f + Mathf.Sqrt(1f - dy / apex));
        float g = vy * vy / (2f * apex);
        float vx = (to.x - from.x) / time;

        for (float t = 0f; t < time;)
        {
            // The arc is x = vx t, y = vy t - g t^2 / 2; this step covers t to next
            float next = Mathf.Min(t + Time.fixedDeltaTime, time);
            Vector2 step = new Vector2(vx * (next - t), vy * (next - t) - 0.5f * g * (next * next - t * t));
            body.linearVelocity = step / Time.fixedDeltaTime;
            yield return new WaitForFixedUpdate();
            t = next;
        }
        body.linearVelocity = Vector2.zero;
    }
}
