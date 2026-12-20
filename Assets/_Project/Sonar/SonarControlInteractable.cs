using UnityEngine;

public sealed class SonarControlInteractable : WorldInteractable
{
    public enum ControlAction { Power, Mode, Center, Hold, Zoom, PanForward, PanRight }
    public ControlAction action;
    public SonarSensor sensor;
    public SonarScreen display;
    Vector3 restPosition;
    Quaternion restRotation;
    float pressedUntil;
    bool initialized;
    public override bool SupportsAdjustment => action>=ControlAction.Zoom;
    public override bool CanInteract(PlayerInteractor actor) => base.CanInteract(actor)&&sensor&&display&&
        (action==ControlAction.Power||sensor.powered);
    public override string Label
    {
        get
        {
            switch(action)
            {
                case ControlAction.Power:return sensor.powered?"Sonarı kapat":"Sonarı aç";
                case ControlAction.Mode:return sensor.fullCircle?"İleri taramaya geç":"360° taramaya geç";
                case ControlAction.Center:return "Görüntüyü merkezle (1×)";
                case ControlAction.Hold:return display.Held?"Canlı görüntüye dön":"Görüntüyü dondur";
                case ControlAction.Zoom:return "Yakınlaştır / uzaklaştır — "+display.zoom.ToString("0.0")+"×";
                case ControlAction.PanForward:return "Görüntüyü ileri / geri kaydır";
                default:return "Görüntüyü sağa / sola kaydır";
            }
        }
    }
    public override void Interact(PlayerInteractor actor)
    {
        if(!CanInteract(actor))return;
        switch(action)
        {
            case ControlAction.Power:display.SetHold(false);sensor.SetPower(!sensor.powered);break;
            case ControlAction.Mode:display.SetHold(false);sensor.ToggleMode();display.CenterView();break;
            case ControlAction.Center:display.CenterView();break;
            case ControlAction.Hold:display.SetHold(!display.Held);break;
            default:Adjust(1);break;
        }
        pressedUntil=Time.time+.16f;
        display.RefreshDisplay(Application.isPlaying?Time.time:0);
    }
    public override void Adjust(float steps)
    {
        if(!sensor||!sensor.powered||!display)return;
        switch(action)
        {
            case ControlAction.Zoom:display.AdjustZoom(steps);break;
            case ControlAction.PanForward:display.AdjustPan(Vector2.up*steps);break;
            case ControlAction.PanRight:display.AdjustPan(Vector2.right*steps);break;
        }
        display.RefreshDisplay(Application.isPlaying?Time.time:0);
    }
    void Start(){restPosition=transform.localPosition;restRotation=transform.localRotation;initialized=true;}
    void LateUpdate()
    {
        if(!initialized||!display)return;
        if(SupportsAdjustment)
        {
            float t=action==ControlAction.Zoom?Mathf.Log(display.zoom,2)/2:
                ((action==ControlAction.PanForward?display.pan.y:display.pan.x)/.75f+1)*.5f;
            transform.localRotation=Quaternion.RotateTowards(transform.localRotation,
                restRotation*Quaternion.AngleAxis(Mathf.Lerp(-130,130,t),Vector3.forward),480*Time.deltaTime);
        }
        else transform.localPosition=Vector3.MoveTowards(transform.localPosition,
            restPosition+(Time.time<pressedUntil?Vector3.back*.002f:Vector3.zero),.035f*Time.deltaTime);
    }
}
