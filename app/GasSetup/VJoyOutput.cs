using System;
using System.Runtime.InteropServices;

internal sealed class VJoyOutput : IDisposable
{
    private const uint Device = 1;
    private const uint AxisX = 0x30, AxisY = 0x31;
    private readonly int minimum, maximum, brakeMinimum, brakeMaximum;
    private int previousGas = -1, previousBrake = -1, previousButtons = -1;

    /// <summary>Falso se nel dispositivo vJoy 1 manca l'asse Y: il gas funziona lo stesso.</summary>
    public bool HasBrake { get; }

    public VJoyOutput()
    {
        if (!vJoyEnabled()) throw new InvalidOperationException("driver vJoy non attivo");
        if (!DriverMatch(out _, out _)) throw new InvalidOperationException("versione driver e libreria vJoy diverse");
        if (!GetVJDAxisExist(Device, AxisX) || GetVJDButtonNumber(Device) < 2 ||
            !GetVJDAxisMin(Device, AxisX, out minimum) || !GetVJDAxisMax(Device, AxisX, out maximum) || maximum <= minimum)
            throw new InvalidOperationException("configura il dispositivo vJoy 1 con asse X e almeno due pulsanti");
        HasBrake = GetVJDAxisExist(Device, AxisY) && GetVJDAxisMin(Device, AxisY, out brakeMinimum) &&
            GetVJDAxisMax(Device, AxisY, out brakeMaximum) && brakeMaximum > brakeMinimum;
        if (!AcquireVJD(Device)) throw new InvalidOperationException("dispositivo vJoy 1 occupato");
        try { Send(0, 0, 0); }
        catch { Dispose(); throw; }
    }

    public void Send(int gas, int brake, int buttons)
    {
        if (previousGas == gas && previousBrake == brake && previousButtons == buttons) return;
        int axis = minimum + (int)((long)gas * (maximum - minimum) / 65535);
        bool axisOk = SetAxis(axis, Device, AxisX);
        bool brakeOk = !HasBrake || SetAxis(brakeMinimum + (int)((long)brake * (brakeMaximum - brakeMinimum) / 65535), Device, AxisY);
        bool upOk = SetBtn((buttons & 1) != 0, Device, 1);
        bool downOk = SetBtn((buttons & 2) != 0, Device, 2);
        if (!axisOk || !brakeOk || !upOk || !downOk)
            throw new InvalidOperationException("vJoy non accetta i dati");
        previousGas = gas;
        previousBrake = brake;
        previousButtons = buttons;
    }

    public void Dispose()
    {
        try
        {
            SetAxis(minimum, Device, AxisX);
            if (HasBrake) SetAxis(brakeMinimum, Device, AxisY);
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
