using UnityEngine;
using UnityEngine.Events;

namespace Neralit.Core.Events
{
    public class StringEventListener : MonoBehaviour
    {
        [SerializeField] private StringEventSO _event;
        [SerializeField] private UnityEvent<string> _response;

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

        private void OnEventRaised(string value)
        {
            _response?.Invoke(value);
        }
    }
}
