using UnityEngine;

public sealed class ShipLadder : MonoBehaviour
{
    public Transform ship;
    public Vector3 ladderCenter=new Vector3(-2.85f,0,-2.8f);
    public float[] deckHeights={.025f,3.625f,7.225f,10.825f};
    public float climbSpeed=1.6f;
    public float sidewaysSpeed=.8f;
    public float sidewaysHalfWidth=.42f;
    public float exitSpeed=2f;
    [Min(.35f)] public float climbStandOff=.62f;
    public float exitX=-5.95f;
    public bool IsClimbing { get; private set; }
    public bool IsExiting { get; private set; }
    Vector3 anchor;
    float passageHeight;
    Quaternion previousRotation;
    float cooldown;
    CharacterController controller;
    ShipWalkthroughController player;

    public bool Near(ShipWalkthroughController actor)
    {
        Vector3 p=ship.InverseTransformPoint(actor.transform.position);
        return p.x<ladderCenter.x && ladderCenter.x-p.x<climbStandOff+.18f &&
            Mathf.Abs(p.z-ladderCenter.z)<.53f && p.y>deckHeights[0]-.3f && p.y<deckHeights[3]+.3f;
    }
    public void Carry()
    {
        if(!IsClimbing || !player)return;
        controller.enabled=false;
        player.transform.position=ship.TransformPoint(anchor);
        Vector3 forward=Vector3.ProjectOnPlane(ship.rotation*Quaternion.Inverse(previousRotation)*player.transform.forward,Vector3.up);
        if(forward.sqrMagnitude>.001f) player.transform.rotation=Quaternion.LookRotation(forward,Vector3.up);
        controller.enabled=true;previousRotation=ship.rotation;
    }
    public bool Step(ShipWalkthroughController actor,Vector2 input,Vector3 view,bool jump,float dt)
    {
        cooldown=Mathf.Max(0,cooldown-dt);
        if(!IsClimbing)
        {
            if(cooldown>0 || !Near(actor) || Mathf.Abs(input.y)<.01f ||
                Vector3.Dot(view*input.y,ship.right)<.08f) return false;
            player=actor;controller=actor.GetComponent<CharacterController>();
            anchor=ship.InverseTransformPoint(actor.transform.position);
            previousRotation=ship.rotation;
            IsClimbing=true;IsExiting=false;
        }
        if(jump){Release();return false;}
        if(IsExiting)
        {
            Vector3 forward=Vector3.ProjectOnPlane(view,ship.up).normalized;
            Vector3 right=Vector3.Cross(ship.up,forward);
            Vector3 motion=Vector3.ClampMagnitude(forward*input.y+right*input.x,1f)*exitSpeed*dt;
            if(motion.sqrMagnitude>0.000001f)
            {
                Vector3 desired=anchor+ship.InverseTransformDirection(motion);
                desired.y=Mathf.MoveTowards(anchor.y,passageHeight,motion.magnitude);
                desired.x=Mathf.Min(desired.x,ladderCenter.x-climbStandOff);
                controller.Move(ship.TransformPoint(desired)-player.transform.position);
                anchor=ship.InverseTransformPoint(player.transform.position);
                if(anchor.x<=exitX+.09f)Release();
                else if(Near(player) && Vector3.Dot(motion,ship.right)>0)IsExiting=false;
            }
            return true;
        }
        // Give the forward-offset first-person camera clearance from the rungs.
        float safeX=ladderCenter.x-climbStandOff;
        if(anchor.x>safeX){
            controller.Move(ship.right*(Mathf.MoveTowards(anchor.x,safeX,exitSpeed*dt)-anchor.x));
            anchor=ship.InverseTransformPoint(player.transform.position);
        }
        Vector3 localView=ship.InverseTransformDirection(view);
        int deck=NearestDeck(anchor.y);
        bool atDeck=Mathf.Abs(anchor.y-deckHeights[deck])<.25f;
        if(atDeck && input.y>0 && localView.x<-.2f && Mathf.Abs(localView.y)<.7f)
        {
            BeginExit(deck);return true;
        }
        if(Mathf.Abs(input.x)>.01f)
        {
            float facing=Vector3.Dot(actor.transform.right,ship.forward);
            float z=Mathf.Clamp(anchor.z+input.x*facing*sidewaysSpeed*dt,
                ladderCenter.z-sidewaysHalfWidth,ladderCenter.z+sidewaysHalfWidth);
            controller.Move(ship.forward*(z-anchor.z));
            anchor=ship.InverseTransformPoint(player.transform.position);
        }
        if(Mathf.Abs(input.y)>.01f)
        {
            float direction=(localView.y<-.12f?-1:1)*input.y;
            float y=Mathf.Clamp(anchor.y+direction*climbSpeed*dt,deckHeights[0],deckHeights[3]);
            controller.Move(ship.up*(y-anchor.y));
            anchor=ship.InverseTransformPoint(player.transform.position);

        }
        previousRotation=ship.rotation;
        return true;
    }
    void BeginExit(int deck)
    {
        IsExiting=true;passageHeight=deckHeights[deck];
    }
    int NearestDeck(float y)
    {
        int best=0;for(int i=1;i<deckHeights.Length;i++)if(Mathf.Abs(y-deckHeights[i])<Mathf.Abs(y-deckHeights[best]))best=i;
        return best;
    }
    public void Release(){IsClimbing=IsExiting=false;cooldown=.5f;}
    void OnDisable(){Release();}
}