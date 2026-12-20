using UnityEngine;
using UnityEngine.Events;

namespace Neralit.Core.Events
{
    public class FloatEventListener : MonoBehaviour
    {
        [SerializeField] private FloatEventSO _event;
        [SerializeField] private UnityEvent<float> _response;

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

        private void OnEventRaised(float value)
        {
            _response?.Invoke(value);
        }
    }
}
