using UnityEngine;
using UnityEngine.Events;

namespace Neralit.Core.Events
{
    /// <summary>
    /// Scene-side bridge that subscribes a UnityEvent response to a GameEventSO asset.
    /// </summary>
    public class GameEventListener : MonoBehaviour
    {
        [SerializeField] private GameEventSO _event;
        [SerializeField] private UnityEvent _response;

        private void OnEnable()
        {
            if (_event != null)
            {
                _event.RegisterListener(OnEventRaised);
            }
        }

        private void OnDisable()
        {
            if (_event != null)
            {
                _event.UnregisterListener(OnEventRaised);
            }
        }

        private void OnEventRaised()
        {
            _response?.Invoke();
        }
    }
}
