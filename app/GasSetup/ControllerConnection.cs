using System;
using System.Collections.Concurrent;
using System.Diagnostics;
using System.IO.Ports;
using System.Text;
using System.Text.RegularExpressions;
using System.Threading;
using System.Threading.Tasks;

internal sealed record ControllerSample(int Adc, int Gas, int Debounce, int Saved, uint Up, uint Down, int Buttons, bool Calibrated,
    int BrakeAdc = -1, int Brake = 0, bool BrakeCalibrated = false);

internal sealed class ControllerConnection : IDisposable
{
    private static readonly Regex SamplePattern = new(
        @"^OK ADC=(-?\d+) GAS=(\d+) CAL=([01]) MIN=\d+ MAX=\d+ DEBOUNCE=(\d+) SAVED=(\d+) UP=(\d+) DOWN=(\d+)(?: BTN=([0-3]))?$",
        RegexOptions.CultureInvariant);
    private static readonly Regex StatePattern = new(
        @"^STATE (-?\d+) (\d+) ([01]) (-?\d+) (\d+) ([01]) (\d+) (\d+) (\d+) ([0-3])$",
        RegexOptions.CultureInvariant);
    private readonly CancellationTokenSource stop = new();
    private readonly ConcurrentQueue<string> commands = new();
    private readonly Task worker;
    public volatile ControllerSample? Sample;
    public volatile string Status = "Connessione in corso…";
    public volatile string Response = "";
    public volatile string BridgeStatus = "";
    /// <summary>Vero se il firmware ha il freno (1.1.0 o successivo).</summary>
    public volatile bool HasBrake;

    public ControllerConnection(string portName) => worker = Task.Run(() => Run(portName));

    public bool IsRunning => !worker.IsCompleted;

    public void Send(string command) => commands.Enqueue(command);

    private void Run(string portName)
    {
        VJoyOutput? output = null;
        try
        {
            using var port = new SerialPort(portName, 115200) { NewLine = "\n", WriteTimeout = 50, DtrEnable = false, RtsEnable = false };
            port.Open();
            port.DiscardInBuffer();
            var clock = Stopwatch.StartNew();
            var line = new StringBuilder();
            bool identified = false, uart = false, discarded = false;
            long nextPoll = 0, lastSample = -1000, nextBridgeRetry = 0;
            while (!stop.IsCancellationRequested)
            {
                long now = clock.ElapsedMilliseconds;
                if ((!identified && now >= 2500) || (identified && now - lastSample >= 2500))
                    throw new TimeoutException("SETUP GAS non risponde");
                if (now - lastSample >= 150 && output != null)
                    output.Send(0, 0, 0);
                if (now - lastSample >= 150 && uart)
                    Sample = null;
                if (identified && commands.TryDequeue(out string? command))
                    port.WriteLine(command);
                if (now >= nextPoll)
                {
                    port.WriteLine(!identified ? "ID?" : HasBrake ? "STATE" : "GET");
                    nextPoll = now + (uart ? 20 : 250);
                }

                foreach (char character in port.ReadExisting())
                {
                    if (character is '\n' or '\r')
                    {
                        if (!discarded && line.Length != 0)
                        {
                            string message = line.ToString();
                            if (message.StartsWith("SETUP-GAS,", StringComparison.Ordinal))
                            {
                                string[] identity = message.Split(',');
                                uart = identity.Length == 3 && identity[2] == "UART";
                                HasBrake = Version.TryParse(identity[1], out Version? version) && version >= new Version(1, 1);
                                if (!identified) lastSample = clock.ElapsedMilliseconds;
                                identified = true;
                                Status = $"SETUP GAS {identity[1]} · {portName} · {(uart ? "ponte seriale" : "USB HID")}";
                            }
                            else if (identified && ParseSample(message) is ControllerSample sample && (!uart || sample.Buttons >= 0))
                            {
                                lastSample = clock.ElapsedMilliseconds;
                                Sample = sample;
                                if (uart)
                                {
                                    if (output == null && now >= nextBridgeRetry)
                                    {
                                        nextBridgeRetry = now + 2000;
                                        try
                                        {
                                            output = new VJoyOutput();
                                            BridgeStatus = HasBrake && !output.HasBrake
                                                ? "Joystick virtuale attivo, ma SENZA FRENO: abilita l'asse Y in Configure vJoy e riconnetti"
                                                : "Joystick virtuale attivo (vJoy 1)";
                                        }
                                        catch (Exception error)
                                        {
                                            BridgeStatus = "Joystick virtuale: " + error.Message;
                                        }
                                    }
                                    if (output != null)
                                        output.Send(sample.Calibrated && sample.Adc >= 0 ? sample.Gas : 0,
                                            sample.BrakeCalibrated && sample.BrakeAdc >= 0 ? sample.Brake : 0, sample.Buttons);
                                }
                            }
                            else if (message.StartsWith("OK ", StringComparison.Ordinal) || message.StartsWith("ERR ", StringComparison.Ordinal))
                                Response = message;
                        }
                        line.Clear();
                        discarded = false;
                    }
                    else if (line.Length < 256)
                        line.Append(character);
                    else
                        discarded = true;
                }
                stop.Token.WaitHandle.WaitOne(uart ? 4 : 15);
            }
        }
        catch (Exception error)
        {
            Status = "Connessione interrotta: " + error.Message;
        }
        finally
        {
            output?.Dispose();
            Sample = null;
            BridgeStatus = "";
        }
    }

    internal static ControllerSample? ParseSample(string line)
    {
        if (line.StartsWith("STATE ", StringComparison.Ordinal)) return ParseState(line);
        Match match = SamplePattern.Match(line);
        if (!match.Success ||
            !int.TryParse(match.Groups[1].Value, out int adc) || adc is < -1 or > 4095 ||
            !int.TryParse(match.Groups[2].Value, out int gas) || gas is < 0 or > 65535 ||
            !int.TryParse(match.Groups[4].Value, out int debounce) ||
            !int.TryParse(match.Groups[5].Value, out int saved) ||
            !uint.TryParse(match.Groups[6].Value, out uint up) ||
            !uint.TryParse(match.Groups[7].Value, out uint down))
            return null;
        int buttons = match.Groups[8].Success ? match.Groups[8].Value[0] - '0' : -1;
        return new(adc, gas, debounce, saved, up, down, buttons, match.Groups[3].Value == "1");
    }

    private static ControllerSample? ParseState(string line)
    {
        Match match = StatePattern.Match(line);
        if (!match.Success ||
            !int.TryParse(match.Groups[1].Value, out int adc) || adc is < -1 or > 4095 ||
            !int.TryParse(match.Groups[2].Value, out int gas) || gas is < 0 or > 65535 ||
            !int.TryParse(match.Groups[4].Value, out int brakeAdc) || brakeAdc is < -1 or > 4095 ||
            !int.TryParse(match.Groups[5].Value, out int brake) || brake is < 0 or > 65535 ||
            !int.TryParse(match.Groups[7].Value, out int debounce) ||
            !uint.TryParse(match.Groups[8].Value, out uint up) ||
            !uint.TryParse(match.Groups[9].Value, out uint down))
            return null;
        return new(adc, gas, debounce, debounce, up, down, match.Groups[10].Value[0] - '0', match.Groups[3].Value == "1",
            brakeAdc, brake, match.Groups[6].Value == "1");
    }

    public void Dispose()
    {
        stop.Cancel();
        try { worker.GetAwaiter().GetResult(); }
        finally { stop.Dispose(); }
    }
}
