# Installs Python 3.12 from python.org for the current user. No administrator is needed, and PATH stays as it is.
# start_windows.bat calls it only when no suitable Python was found and winget could not install it.
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
$file = Join-Path $env:TEMP 'python-3.12.10-amd64.exe'
try {
    Invoke-WebRequest 'https://www.python.org/ftp/python/3.12.10/python-3.12.10-amd64.exe' -OutFile $file -UseBasicParsing
    $s = Get-AuthenticodeSignature $file
    if ($s.Status -ne 'Valid' -or $s.SignerCertificate.Subject -notmatch 'Python Software Foundation') { throw 'The downloaded file is not signed by the Python Software Foundation.' }
    $p = Start-Process $file -ArgumentList '/quiet InstallAllUsers=0 PrependPath=0 Include_launcher=0 Include_test=0 Shortcuts=0' -Wait -PassThru
    exit $p.ExitCode
} catch {
    Write-Host "  $($_.Exception.Message)"
    exit 1
} finally {
    Remove-Item $file -ErrorAction SilentlyContinue
}
