using System;
using System.Collections.Generic;
using UnityEngine;

namespace Neralit.Core.Events
{
    /// <summary>
    /// Parameterless ScriptableObject event channel for decoupling game systems
    /// without hard scene references or per-frame polling.
    /// </summary>
    [CreateAssetMenu(menuName = "Neralit/Events/Game Event", fileName = "GameEvent_New")]
    public class GameEventSO : ScriptableObject
    {
        private readonly List<Action> _listeners = new List<Action>();

        public void Raise()
        {
            // Iterate backwards so listeners may safely unsubscribe during invocation.
            for (int i = _listeners.Count - 1; i >= 0; i--)
            {
                _listeners[i]?.Invoke();
            }
        }

        public void RegisterListener(Action listener)
        {
            if (listener != null && !_listeners.Contains(listener))
            {
                _listeners.Add(listener);
            }
        }

        public void UnregisterListener(Action listener)
        {
            if (listener != null)
            {
                _listeners.Remove(listener);
            }
        }
    }
}
