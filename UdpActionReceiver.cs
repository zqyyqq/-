using UnityEngine;
using System.Net;
using System.Net.Sockets;
using System.Text;
using System.Threading;

public class UdpActionReceiver : MonoBehaviour
{
    private UdpClient udpClient;
    private Thread receiveThread;
    private string receiveJson = "";

    // 对外可读取的动作开关，直接给画面控制脚本调用
    public bool genBeast;
    public bool switchScene;
    public bool showText;

    void Start()
    {
        // 和Python端口保持一致 5055
        udpClient = new UdpClient(5055);
        receiveThread = new Thread(ReceiveLoop);
        receiveThread.IsBackground = true;
        receiveThread.Start();
    }

    void ReceiveLoop()
    {
        IPEndPoint remoteEp = new IPEndPoint(IPAddress.Any, 5055);
        while (true)
        {
            byte[] data = udpClient.Receive(ref remoteEp);
            receiveJson = Encoding.UTF8.GetString(data);
        }
    }

    void Update()
    {
        if (!string.IsNullOrEmpty(receiveJson))
        {
            SignalData data = JsonUtility.FromJson<SignalData>(receiveJson);
            genBeast = data.gen_beast;
            switchScene = data.switch_scene;
            showText = data.show_text;
        }
    }

    void OnDestroy()
    {
        receiveThread.Abort();
        udpClient.Close();
    }

    [System.Serializable]
    public class SignalData
    {
        public bool gen_beast;
        public bool switch_scene;
        public bool show_text;
    }
}