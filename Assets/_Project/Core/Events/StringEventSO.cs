using System;
using System.Collections.Generic;
using UnityEngine;

namespace Neralit.Core.Events
{
    /// <summary>
    /// Typed string event channel for interaction prompts and concise diegetic status messages.
    /// </summary>
    [CreateAssetMenu(menuName = "Neralit/Events/String Event", fileName = "StringEvent_New")]
    public class StringEventSO : ScriptableObject
    {
        private readonly List<Action<string>> _listeners = new List<Action<string>>();

        public void Raise(string value)
        {
            for (int i = _listeners.Count - 1; i >= 0; i--)
            {
                _listeners[i]?.Invoke(value);
            }
        }

        public void RegisterListener(Action<string> listener)
        {
            if (listener != null && !_listeners.Contains(listener))
            {
                _listeners.Add(listener);
            }
        }

        public void UnregisterListener(Action<string> listener)
        {
            if (listener != null)
            {
                _listeners.Remove(listener);
            }
        }
    }
}
