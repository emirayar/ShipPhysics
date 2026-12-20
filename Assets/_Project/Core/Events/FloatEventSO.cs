using System;
using System.Collections.Generic;
using UnityEngine;

namespace Neralit.Core.Events
{
    /// <summary>
    /// Typed float event channel for metrics such as oxygen, warmth, fuel,
    /// lab machine progress, and ship maintenance percentage.
    /// </summary>
    [CreateAssetMenu(menuName = "Neralit/Events/Float Event", fileName = "FloatEvent_New")]
    public class FloatEventSO : ScriptableObject
    {
        private readonly List<Action<float>> _listeners = new List<Action<float>>();

        public void Raise(float value)
        {
            for (int i = _listeners.Count - 1; i >= 0; i--)
            {
                _listeners[i]?.Invoke(value);
            }
        }

        public void RegisterListener(Action<float> listener)
        {
            if (listener != null && !_listeners.Contains(listener))
            {
                _listeners.Add(listener);
            }
        }

        public void UnregisterListener(Action<float> listener)
        {
            if (listener != null)
            {
                _listeners.Remove(listener);
            }
        }
    }
}
