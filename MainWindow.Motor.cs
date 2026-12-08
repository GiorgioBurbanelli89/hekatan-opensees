using System;
using System.Diagnostics;
using System.IO;
using System.Text;
using System.Text.Json;
using System.Threading.Tasks;
using System.Windows;

namespace HekatanOpenSees
{
    // OpenSees NO viene incluido en Hekatan OpenSees. hk_ops.py lo busca (DLL -> openseespy -> OpenSees.exe);
    // si no hay ninguno, se muestra el aviso con las dos fuentes oficiales. Nada se instala solo.
    public partial class MainWindow
    {
        internal string _motor;   // "dll" | "openseespy" | "exe" | "" (ninguno) | null (sin comprobar)

        private static string ConfigMotor => Path.Combine(
            Environment.GetFolderPath(Environment.SpecialFolder.ApplicationData), "HekatanOpenSees", "motor.json");

        // Pregunta a hk_ops.py qué motor hay (python hk_ops.py --motor) y muestra u oculta el aviso.
        private async Task<string> DetectarMotor()
        {
            string motor = "", ruta = "";
            try
            {
                var psi = new ProcessStartInfo("python", $"\"{Path.Combine(AppContext.BaseDirectory, "hk_ops.py")}\" --motor")
                {
                    RedirectStandardOutput = true, RedirectStandardError = true, UseShellExecute = false, CreateNoWindow = true,
                    StandardOutputEncoding = Encoding.UTF8
                };
                psi.Environment["PYTHONIOENCODING"] = "utf-8";
                using var p = Process.Start(psi);
                var so = await p.StandardOutput.ReadToEndAsync();
                await p.WaitForExitAsync();
                foreach (var ln in so.Split('\n'))
                {
                    if (!ln.TrimStart().StartsWith("{")) continue;
                    using var j = JsonDocument.Parse(ln);
                    motor = j.RootElement.GetProperty("motor").GetString() ?? "";
                    ruta = j.RootElement.GetProperty("ruta").GetString() ?? "";
                }
            }
            catch (Exception ex) { StatusText.Text = "No pude correr Python para buscar OpenSees: " + ex.Message; }
            _motor = motor;
            AvisoMotor.Visibility = motor.Length == 0 ? Visibility.Visible : Visibility.Collapsed;
            MotorText.Text = motor switch
            {
                "dll" => "Hekatan OpenSees · motor: OpenSees.dll (" + ruta + ")",
                "openseespy" => "Hekatan OpenSees · motor: openseespy",
                "exe" => "Hekatan OpenSees · motor: OpenSees.exe (" + ruta + ")",
                _ => "Hekatan OpenSees · sin motor: OpenSees no está incluido"
            };
            MotorText.ToolTip = ruta.Length > 0 ? ruta : null;
            return motor;
        }

        private void AbrirEnlace_RequestNavigate(object sender, System.Windows.Navigation.RequestNavigateEventArgs e)
        {
            try { Process.Start(new ProcessStartInfo(e.Uri.AbsoluteUri) { UseShellExecute = true }); } catch { }
            e.Handled = true;
        }

        private void CopiarPip_Click(object sender, RoutedEventArgs e)
        {
            try { Clipboard.SetText(PipCmd.Text); StatusText.Text = "Copiado: " + PipCmd.Text + " (córrelo en tu terminal y pulsa «Volver a buscar»)"; } catch { }
        }

        private async void BuscarMotor_Click(object sender, RoutedEventArgs e)
        {
            if ((await DetectarMotor()).Length > 0) Run();
            else StatusText.Text = "Sigo sin encontrar OpenSees";
        }

        private async void IndicarRutaMotor_Click(object sender, RoutedEventArgs e)
        {
            var dlg = new Microsoft.Win32.OpenFileDialog
            {
                Title = "Ruta de OpenSees.exe (descargado de github.com/OpenSees/OpenSees u opensees.berkeley.edu)",
                Filter = "OpenSees (OpenSees.exe, OpenSees.dll)|OpenSees*.exe;OpenSees*.dll|Todos (*.exe;*.dll)|*.exe;*.dll"
            };
            if (dlg.ShowDialog(this) != true) return;
            try
            {
                Directory.CreateDirectory(Path.GetDirectoryName(ConfigMotor));
                File.WriteAllText(ConfigMotor, JsonSerializer.Serialize(new { ruta = dlg.FileName }), new UTF8Encoding(false));
            }
            catch (Exception ex) { StatusText.Text = "No pude guardar la ruta: " + ex.Message; return; }
            if ((await DetectarMotor()).Length > 0) { StatusText.Text = "Motor guardado: " + dlg.FileName; Run(); }
            else StatusText.Text = "Esa ruta no sirve como motor de OpenSees";
        }
    }
}
