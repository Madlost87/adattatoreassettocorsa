using System;
using System.Drawing;
using System.IO.Ports;
using System.Windows.Forms;

ApplicationConfiguration.Initialize();
string? autoPort = args is ["--port", var port] ? port : null;
Application.Run(new MainForm(autoPort));

sealed class MainForm : Form
{
    private readonly ComboBox ports = new() { DropDownStyle = ComboBoxStyle.DropDownList };
    private readonly Label state = new() { AutoSize = true, Text = "Seleziona la porta di SETUP GAS" };
    private readonly Label bridge = new() { AutoSize = true };
    private readonly Label response = new() { AutoSize = true };
    private readonly Label values = new() { AutoSize = true };
    private readonly Label buttons = new() { AutoSize = true };
    private readonly ProgressBar gas = new() { Maximum = 100, Width = 480, Height = 32 };
    private readonly Label gasTitle = new() { AutoSize = true, Text = "Gas" };
    private readonly Label brakeTitle = new() { AutoSize = true, Text = "Freno" };
    private readonly ProgressBar brake = new() { Maximum = 100, Width = 480, Height = 32 };
    private readonly ComboBox debounce = new() { DropDownStyle = ComboBoxStyle.DropDownList };
    private readonly NumericUpDown custom = new() { Minimum = 2, Maximum = 30, Value = 5 };
    private readonly Timer timer = new() { Interval = 100 };
    private ControllerConnection? connection;
    private readonly string? autoPort;
    private bool autoReconnect;
    private long nextReconnect;

    public MainForm(string? autoPort)
    {
        this.autoPort = autoPort;
        autoReconnect = autoPort != null;
        if (autoReconnect) WindowState = FormWindowState.Minimized;
        Text = "SETUP GAS – Configurazione gas e freno";
        ClientSize = new Size(570, 720);
        var panel = new FlowLayoutPanel {
            Dock = DockStyle.Fill, FlowDirection = FlowDirection.TopDown,
            WrapContents = false, Padding = new Padding(18), AutoScroll = true
        };
        Controls.Add(panel);
        panel.Controls.Add(new Label { Text = "Porta COM", AutoSize = true });
        panel.Controls.Add(ports);
        AddButton(panel, "Aggiorna porte", RefreshPorts);
        AddButton(panel, "Connetti", Connect);
        AddButton(panel, "Disconnetti", () => {
            autoReconnect = false;
            Disconnect();
        });
        panel.Controls.AddRange(new Control[] { state, bridge, gasTitle, gas, brakeTitle, brake, values, buttons, response });
        panel.Controls.Add(new Label { Text = "Cambio", AutoSize = true });
        debounce.Items.AddRange(new[] { "Rapida (3 ms)", "Standard (5 ms)", "Più stabile (12 ms)", "Personalizzata" });
        debounce.SelectedIndex = 1;
        panel.Controls.Add(debounce);
        panel.Controls.Add(custom);
        AddButton(panel, "Applica per provare", () => Send("DEBOUNCE " + Debounce()));
        AddButton(panel, "Salva filtro sull'ESP32", () => { Send("DEBOUNCE " + Debounce()); Send("DEBOUNCE SAVE"); });
        AddCalibration(panel, "Calibrazione gas", "CAL");
        AddCalibration(panel, "Calibrazione freno", "BRAKE");
        AddButton(panel, "Azzera contatori", () => Send("COUNTERS CLEAR"));
        timer.Tick += (_, _) => {
            Reconnect();
            UpdateDisplay();
        };
        timer.Start();
        RefreshPorts();
    }

    private void AddCalibration(FlowLayoutPanel panel, string title, string command)
    {
        panel.Controls.Add(new Label { Text = title, AutoSize = true });
        var row = new FlowLayoutPanel { AutoSize = true, WrapContents = false, Margin = new Padding(0) };
        AddButton(row, "Imposta 0%", () => Send(command + " ZERO"));
        AddButton(row, "Imposta 100%", () => Send(command + " FULL"));
        AddButton(row, "Salva sull'ESP32", () => Send(command + " SAVE"));
        panel.Controls.Add(row);
    }

    private static void AddButton(FlowLayoutPanel panel, string title, Action action)
    {
        var button = new Button { Text = title, AutoSize = true };
        button.Click += (_, _) => action();
        panel.Controls.Add(button);
    }

    private int Debounce() => debounce.SelectedIndex switch { 0 => 3, 1 => 5, 2 => 12, _ => (int)custom.Value };

    private void RefreshPorts()
    {
        string previous = ports.Text;
        ports.Items.Clear();
        ports.Items.AddRange(SerialPort.GetPortNames());
        if (ports.Items.Contains(previous)) ports.SelectedItem = previous;
        else if (ports.Items.Count == 1) ports.SelectedIndex = 0;
    }

    private void Connect()
    {
        if (ports.SelectedItem is not string portName)
        {
            state.Text = "Seleziona la porta COM di SETUP GAS";
            return;
        }
        autoReconnect = string.Equals(portName, autoPort, StringComparison.OrdinalIgnoreCase);
        OpenPort(portName);
    }

    private void Reconnect()
    {
        long now = Environment.TickCount64;
        if (!autoReconnect || autoPort == null || connection?.IsRunning == true || now < nextReconnect) return;
        nextReconnect = now + 2000;
        string? portName = Array.Find(SerialPort.GetPortNames(),
            name => string.Equals(name, autoPort, StringComparison.OrdinalIgnoreCase));
        if (portName == null)
        {
            Disconnect();
            state.Text = $"In attesa di SETUP GAS su {autoPort}";
            return;
        }
        RefreshPorts();
        ports.SelectedItem = portName;
        OpenPort(portName);
    }

    private void OpenPort(string portName)
    {
        Disconnect();
        connection = new ControllerConnection(portName);
        UpdateDisplay();
    }

    private void Send(string command)
    {
        if (connection == null) response.Text = "Connetti SETUP GAS prima di inviare un comando.";
        else connection.Send(command);
    }

    private void UpdateDisplay()
    {
        if (connection == null) return;
        state.Text = connection.Status;
        bridge.Text = connection.BridgeStatus;
        response.Text = connection.Response;
        ControllerSample? sample = connection.Sample;
        if (sample == null)
        {
            gas.Value = brake.Value = 0;
            values.Text = "In attesa di dati";
            buttons.Text = "";
            return;
        }
        gas.Value = sample.Gas * 100 / 65535;
        brake.Value = sample.Brake * 100 / 65535;
        gasTitle.Text = $"Gas: {gas.Value}%   (ADC {sample.Adc}{(sample.Calibrated ? "" : ", da calibrare")})";
        brakeTitle.Text = connection.HasBrake
            ? $"Freno: {brake.Value}%   (ADC {sample.BrakeAdc}{(sample.BrakeCalibrated ? "" : ", da calibrare")})"
            : "Freno: serve il firmware 1.1.0";
        values.Text = $"Filtro pulsanti: {sample.Debounce}/{sample.Saved} ms";
        buttons.Text = sample.Buttons < 0
            ? $"Marcia su: {sample.Up} conferme   Marcia giù: {sample.Down} conferme"
            : $"Marcia su: {((sample.Buttons & 1) != 0 ? "premuto" : "rilasciato")} ({sample.Up})   " +
              $"Marcia giù: {((sample.Buttons & 2) != 0 ? "premuto" : "rilasciato")} ({sample.Down})";
    }

    private void Disconnect()
    {
        connection?.Dispose();
        connection = null;
        state.Text = "Disconnesso";
        bridge.Text = response.Text = values.Text = buttons.Text = "";
        gas.Value = brake.Value = 0;
        gasTitle.Text = "Gas";
        brakeTitle.Text = "Freno";
    }

    protected override void OnFormClosed(FormClosedEventArgs e)
    {
        timer.Dispose();
        Disconnect();
        base.OnFormClosed(e);
    }
}
