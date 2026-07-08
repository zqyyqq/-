using UnityEngine;
using System.IO;

public class SceneControl : MonoBehaviour
{
    public UdpActionReceiver udpRecv;
    public Renderer beastPlane;
    public Renderer mountainPlane;
    public GameObject textUI;

    string beastPath = @"C:\Users\你的电脑用户名\Desktop\身绘山海项目\ai_output\beast.png";
    string[] mountainPaths = {
        @"C:\Users\你的电脑用户名\Desktop\身绘山海项目\ai_output\kunlun.png",
        @"C:\Users\你的电脑用户名\Desktop\身绘山海项目\ai_output\sea.png",
        @"C:\Users\你的电脑用户名\Desktop\身绘山海项目\ai_output\desert.png"
    };
    int mountainIndex = 0;

    void Update()
    {
        if (udpRecv == null)
        {
            return;
        }

        if (udpRecv.genBeast && File.Exists(beastPath))
        {
            Texture2D beastTex = LoadPNG(beastPath);
            if (beastPlane != null && beastPlane.material != null)
            {
                beastPlane.material.mainTexture = beastTex;
            }
            udpRecv.genBeast = false;
        }

        if (udpRecv.switchScene)
        {
            mountainIndex = (mountainIndex + 1) % mountainPaths.Length;
            Texture2D mountainTex = LoadPNG(mountainPaths[mountainIndex]);
            if (mountainPlane != null && mountainPlane.material != null)
            {
                mountainPlane.material.mainTexture = mountainTex;
            }
            udpRecv.switchScene = false;
        }

        if (textUI != null)
        {
            textUI.SetActive(udpRecv.showText);
        }
    }

    Texture2D LoadPNG(string path)
    {
        byte[] bytes = File.ReadAllBytes(path);
        Texture2D tex = new Texture2D(2, 2, TextureFormat.RGBA32, false);
        tex.LoadImage(bytes);
        return tex;
    }
}
