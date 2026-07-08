using UnityEngine;
using UnityEngine.UI;

public class WebCamBackground : MonoBehaviour
{
    public RawImage backgroundRaw;
    private WebCamTexture camTex;

    void Start()
    {
        Application.RequestUserAuthorization(UserAuthorization.WebCam);
        if (Application.HasUserAuthorization(UserAuthorization.WebCam))
        {
            WebCamDevice[] devices = WebCamTexture.devices;
            if (devices.Length > 0)
            {
                camTex = new WebCamTexture(devices[0].name, 1280, 720, 30);
                backgroundRaw.texture = camTex;
                camTex.Play();
            }
        }
    }

    void OnDestroy()
    {
        if(camTex != null) camTex.Stop();
    }
}