using System;
using System.Runtime.InteropServices;

internal sealed class VJoyOutput : IDisposable
{
    private const uint Device = 1;
    private const uint AxisX = 0x30;
    private readonly int minimum, maximum;
    private int previousGas = -1, previousButtons = -1;

    public VJoyOutput()
    {
        if (!vJoyEnabled()) throw new InvalidOperationException("driver vJoy non attivo");
        if (!DriverMatch(out _, out _)) throw new InvalidOperationException("versione driver e libreria vJoy diverse");
        if (!GetVJDAxisExist(Device, AxisX) || GetVJDButtonNumber(Device) < 2 ||
            !GetVJDAxisMin(Device, AxisX, out minimum) || !GetVJDAxisMax(Device, AxisX, out maximum) || maximum <= minimum)
            throw new InvalidOperationException("configura il dispositivo vJoy 1 con asse X e almeno due pulsanti");
        if (!AcquireVJD(Device)) throw new InvalidOperationException("dispositivo vJoy 1 occupato");
        try { Send(0, 0); }
        catch { Dispose(); throw; }
    }

    public void Send(int gas, int buttons)
    {
        if (previousGas == gas && previousButtons == buttons) return;
        int axis = minimum + (int)((long)gas * (maximum - minimum) / 65535);
        bool axisOk = SetAxis(axis, Device, AxisX);
        bool upOk = SetBtn((buttons & 1) != 0, Device, 1);
        bool downOk = SetBtn((buttons & 2) != 0, Device, 2);
        if (!axisOk || !upOk || !downOk)
            throw new InvalidOperationException("vJoy non accetta i dati");
        previousGas = gas;
        previousButtons = buttons;
    }

    public void Dispose()
    {
        try
        {
            SetAxis(minimum, Device, AxisX);
            SetBtn(false, Device, 1);
            SetBtn(false, Device, 2);
        }
        finally { RelinquishVJD(Device); }
    }

    private const string Library = "vJoyInterface.dll";
    [DllImport(Library)] private static extern bool vJoyEnabled();
    [DllImport(Library)] private static extern bool DriverMatch(out ushort dll, out ushort driver);
    [DllImport(Library)] private static extern bool GetVJDAxisExist(uint device, uint axis);
    [DllImport(Library)] private static extern int GetVJDButtonNumber(uint device);
    [DllImport(Library)] private static extern bool GetVJDAxisMin(uint device, uint axis, out int minimum);
    [DllImport(Library)] private static extern bool GetVJDAxisMax(uint device, uint axis, out int maximum);
    [DllImport(Library)] private static extern bool AcquireVJD(uint device);
    [DllImport(Library)] private static extern void RelinquishVJD(uint device);
    [DllImport(Library)] private static extern bool SetAxis(int value, uint device, uint axis);
    [DllImport(Library)] private static extern bool SetBtn(bool pressed, uint device, byte button);
}
