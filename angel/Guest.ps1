# Local guest worker. The launcher supplies a validated, hex-encoded JSON envelope.
[CmdletBinding()]
param([Parameter(Mandatory)][ValidatePattern('^[0-9a-f]+$')][string] $Payload)
$ErrorActionPreference = 'Stop'
if ($Payload) { [Console]::Error.WriteLine("ANGEL_WORKER_BEGIN") }
$ProgressPreference = 'SilentlyContinue'
$WarningPreference = 'SilentlyContinue'
$InformationPreference = 'SilentlyContinue'
$env:PSModulePath = "$PSHOME\Modules;$env:ProgramFiles\WindowsPowerShell\Modules"
$env:Path = "$env:SystemRoot\System32;$env:SystemRoot;$env:SystemRoot\System32\Wbem;$PSHOME"
# Only fixed identifiers and a source line leave the worker on failure.
function Stop-LabCheck([string]$Stage, [int]$Code, [int]$Line, [string]$Reason) {
    [Console]::Error.WriteLine("ANGEL_STAGE|$Stage|$Line|$Reason")
    exit $Code
}
$stage = 'worker.encoding'
[Console]::Error.WriteLine("ANGEL_PROGRESS|worker.encoding")
try {
    [Console]::OutputEncoding = New-Object Text.UTF8Encoding($false)
    $stage = 'worker.payload'
    [Console]::Error.WriteLine("ANGEL_PROGRESS|worker.payload")
    $bytes = for ($i=0; $i -lt $Payload.Length; $i+=2) { [Convert]::ToByte($Payload.Substring($i,2),16) }
    $jobData = [Text.Encoding]::UTF8.GetString([byte[]]$bytes) | ConvertFrom-Json
    $stage = 'cim.os'
    [Console]::Error.WriteLine("ANGEL_PROGRESS|cim.os")
    $os = Get-CimInstance -ClassName Win32_OperatingSystem
    $stage = 'cim.system'
    [Console]::Error.WriteLine("ANGEL_PROGRESS|cim.system")
    $vm = Get-CimInstance -ClassName Win32_ComputerSystem
    $stage = 'identity.token'
    [Console]::Error.WriteLine("ANGEL_PROGRESS|identity.token")
    $who = [Security.Principal.WindowsIdentity]::GetCurrent()
    $principal = New-Object Security.Principal.WindowsPrincipal($who)
    if (-not $vm.Name -or $vm.Name -ne $jobData.computer) { Stop-LabCheck 'identity.name' 3 0 mismatch }
    if ($os.BuildNumber -ne '26100') { Stop-LabCheck 'identity.build' 3 0 mismatch }
    if ($os.ProductType -notin 2,3) { Stop-LabCheck 'identity.product' 3 0 mismatch }
    if (-not $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) { Stop-LabCheck 'identity.admin' 3 0 denied }
    $stage = 'identity.binding'
    [Console]::Error.WriteLine("ANGEL_PROGRESS|identity.binding")
    $uid = (Get-ItemProperty -LiteralPath 'HKLM:\SOFTWARE\Microsoft\Cryptography' -Name MachineGuid).MachineGuid
    $binding = (Get-ItemProperty -LiteralPath 'HKLM:\SOFTWARE\AngelAI' -Name Enrollment).Enrollment
    $sha = [Security.Cryptography.SHA256]::Create()
    try {
        $raw = [Text.Encoding]::UTF8.GetBytes($uid.ToLowerInvariant()+'/'+$vm.Name.ToUpperInvariant())
        $expectedId = [BitConverter]::ToString($sha.ComputeHash($raw)).Replace('-','').ToLowerInvariant()
    } finally { $sha.Dispose() }
    if (-not $uid -or $binding -cne $expectedId -or $jobData.binding -cne $binding) { Stop-LabCheck 'identity.binding' 3 0 mismatch }
    $kind = $jobData.step.kind
    if ($kind -eq 'inventory') { [Console]::Error.WriteLine("ANGEL_IDENTITY_CHECKED") }
    $a = $jobData.step.args
    $n = $a.name
    $domainName = $a.domain
    $roles = @{ dns='DNS'; dhcp='DHCP'; iis='Web-Server'; ad='AD-Domain-Services'; gpmc='GPMC'
                files='FS-FileServer'; backup='Windows-Server-Backup'; ca='ADCS-Cert-Authority' }
    $root = 'C:\AngelLab'
    $dc = $os.ProductType -eq 2
    if ($dc -and $kind -in 'forest','ou','user','group','roster','policy','baseline','share','folder_read' -and $vm.Domain -notmatch '^[a-zA-Z][a-zA-Z0-9-]{0,14}\.(test|example)$') { Stop-LabCheck 'domain.scope' 3 0 mismatch }
    $stage = 'restart.query'
    [Console]::Error.WriteLine("ANGEL_PROGRESS|restart.query")
    $pending = (Test-Path 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Component Based Servicing\RebootPending') -or
        (Test-Path 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\WindowsUpdate\Auto Update\RebootRequired')
    if ($kind -in 'ou','user','group','policy','directory','folder_read','roster','share','baseline' -and -not $dc) { exit 5 }
    if ($kind -in 'ou','user','group','policy','record','scope','folder','folder_read','share','baseline' -and
        ($n -notmatch '^[a-zA-Z][a-zA-Z0-9_-]{0,19}$' -or $n -match '^(admin|administrator|administrators|guest|krbtgt|system|everyone|default|con|prn|aux|nul|com\d|lpt\d)$')) { exit 5 }
    if (($kind -in 'forest','zone','record','lab_cert' -or ($kind -eq 'scope' -and $domainName)) -and $domainName -notmatch '^[a-zA-Z](?:[a-zA-Z0-9-]{0,13}[a-zA-Z0-9])?\.(test|example)$') { exit 5 }
    if ($kind -eq 'role' -and -not $roles.ContainsKey([string]$a.role)) { exit 5 }
    if ($kind -in 'record','scope') {
        $addresses = if ($kind -eq 'record') { $a.ip } else { $a.start; $a.end }
        foreach ($address in $addresses) {
            if ($address -notmatch '^(10\.\d{1,3}|172\.(1[6-9]|2\d|3[01])|192\.168)\.\d{1,3}\.\d{1,3}$') { exit 5 }
            $v = ([ipaddress]$address).GetAddressBytes()
            if ($v[3] -in 0,255) { exit 5 }
        }
        if ($kind -eq 'scope' -and (($a.start -replace '\.\d+$','') -ne ($a.end -replace '\.\d+$','') -or
            ([ipaddress]$a.start).GetAddressBytes()[3] -ge ([ipaddress]$a.end).GetAddressBytes()[3])) { exit 5 }
    }
    if ($kind -in 'folder','permissions','folder_read','share' -and (Test-Path -LiteralPath $root)) {
        if ((Get-Item -LiteralPath $root -Force).Attributes -band [IO.FileAttributes]::ReparsePoint) { exit 4 }
    }
    $pathArgs = @{}
    if ($a.parent) {
        if ($kind -notin 'user','group','roster' -or $a.parent -notmatch '^[a-zA-Z][a-zA-Z0-9_-]{0,19}$') { exit 5 }
        $pathArgs.Path = 'OU=' + $a.parent + ',' + (Get-ADDomain).DistinguishedName
    }
    if ($kind -eq 'folder_read' -and $jobData.mode -eq 'apply') {
        $targetDir=Join-Path $root $n
        if (@(Get-ChildItem -LiteralPath $targetDir -Force | Select-Object -First 1).Count) {exit 4}
    }
    if ($kind -eq 'roster' -and ($a.parent -notmatch '^[a-z][a-z0-9_-]{0,14}$' -or $a.group -ne ('lab'+$a.parent) -or $a.count -notmatch '^([1-9][0-9]?|100)$')) { exit 5 }
    if ($kind -eq 'share' -and ($a.group -ne ('lab'+$n) -or $n.Length -gt 15)) { exit 5 }
    if ($kind -eq 'baseline' -and $n -ne 'angelscreenlock') { exit 5 }
    $targets = @()
    if ($kind -eq 'baseline' -and $a.departments) {
        if ($a.departments -notmatch '^[a-z][a-z0-9_-]{0,14}(,[a-z][a-z0-9_-]{0,14}){0,7}$') {exit 5}
        $base = (Get-ADDomain).DistinguishedName
        $targets = @($a.departments.Split(',') | ForEach-Object { 'OU='+$_+','+$base })
    }
    $gpoKey = 'HKCU\Software\Policies\Microsoft\Windows\Control Panel\Desktop'
    $gpoValues = @{ScreenSaverIsSecure='1';ScreenSaveActive='1';ScreenSaveTimeOut='900'}
    function Get-DepartmentGroup {
        $g = Get-ADGroup -Identity $a.group -Properties Description
        if ($g.Description -ne 'AngelAI lab readers' -or $g.GroupScope -ne 'Global' -or $g.GroupCategory -ne 'Security') {exit 4}
        return $g
    }
    function Get-LabState {
        switch ($kind) {
            'iis_health' {
                if (-not (Get-WindowsFeature Web-Server).Installed) {return @{installed=$false;responding=$false}}
                $service = Get-Service -Name W3SVC
                $code = 0
                if ($service.Status -eq 'Running') {
                    $client = [Net.HttpWebRequest]::Create('http://127.0.0.1/')
                    $client.Proxy = $null
                    $client.AllowAutoRedirect = $false
                    $client.Timeout = 5000
                    try {
                        $response = $client.GetResponse()
                        try { $code = [int]$response.StatusCode } finally { $response.Close() }
                    } catch [Net.WebException] { if ($_.Exception.Response) { $code = [int]$_.Exception.Response.StatusCode; $_.Exception.Response.Close() } }
                }
                return @{installed=$true;service=[string]$service.Status;httpStatus=$code;responding=($code -eq 200)}
            }
            'lab_cert' {
                $subject = 'CN=' + $domainName
                $certs = @(Get-ChildItem Cert:\LocalMachine\My | Where-Object Subject -eq $subject)
                if ($certs.Count -gt 1) {exit 4}
                if ($certs.Count -eq 0) {return @{present=$false}}
                $cert = $certs[0]
                if ($cert.FriendlyName -ne 'AngelAI lab TLS' -or $cert.Issuer -ne $subject -or -not $cert.HasPrivateKey -or $cert.NotAfter -le (Get-Date) -or $cert.GetNameInfo([Security.Cryptography.X509Certificates.X509NameType]::DnsName,$false) -ne $domainName) {exit 4}
                return @{present=$true;expires=$cert.NotAfter.ToUniversalTime().ToString('o');dns=$domainName;trustedByApp=$false}
            }
            'folder_read' {
                if ($a.group -notmatch '^lab[a-z0-9_-]{1,17}$') { exit 5 }
                $group = Get-ADGroup -Identity $a.group -Properties Description
                if ($group.Description -ne 'AngelAI lab readers' -or $group.GroupScope -ne 'Global' -or $group.GroupCategory -ne 'Security') { exit 4 }
                $path = Join-Path $root $n
                $item = Get-Item -LiteralPath $path -Force
                if (-not $item.PSIsContainer -or ($item.Attributes -band [IO.FileAttributes]::ReparsePoint)) {exit 4}
                $acl = Get-Acl -LiteralPath $path
                $rules = @($acl.GetAccessRules($true,$true,[Security.Principal.SecurityIdentifier]) | Where-Object { $_.IdentityReference.Value -eq $group.SID.Value })
                $expected = New-Object Security.AccessControl.FileSystemAccessRule($group.SID,'Read','ContainerInherit,ObjectInherit','None','Allow')
                if ($rules.Count -and ($rules.Count -ne 1 -or $rules[0].AccessControlType -ne 'Allow' -or $rules[0].IsInherited -or $rules[0].FileSystemRights -ne $expected.FileSystemRights -or $rules[0].InheritanceFlags -ne $expected.InheritanceFlags -or $rules[0].PropagationFlags -ne 'None')) {exit 4}
                return @{present=($rules.Count -eq 1);directReadRule=($rules.Count -eq 1)}
            }
            'roster' {
                $g = Get-DepartmentGroup
                if ($g.DistinguishedName -ne ('CN='+$a.group+','+$pathArgs.Path)) {exit 4}
                $missing = 0
                $members = 0
                for($i=1;$i -le [int]$a.count;$i++) {
                    $login = '{0}-{1:000}' -f $a.parent,$i
                    $u = Get-ADUser -Filter "SamAccountName -eq '$login'" -Properties MemberOf,Description
                    if (-not $u) { $missing++;continue }
                    if ($u.Enabled -or $u.Description -ne 'AngelAI department account' -or $u.DistinguishedName -ne ('CN='+$login+','+$pathArgs.Path)) {exit 4}
                    if ($u.MemberOf -contains $g.DistinguishedName) {$members++}
                }
                return @{present=($members -eq [int]$a.count);disabledMembers=$members;missing=$missing;requested=[int]$a.count}
            }
            'share' {
                $g = Get-DepartmentGroup
                $path = Join-Path $root $n
                $dir = Get-Item -LiteralPath $path -Force
                if (-not $dir.PSIsContainer -or ($dir.Attributes -band [IO.FileAttributes]::ReparsePoint)) {exit 4}
                $item = @(Get-SmbShare | Where-Object Name -eq $n)
                if (-not $item.Count) {
                    if (@(Get-ChildItem -LiteralPath $path -Force | Select-Object -First 1).Count) {exit 4}
                    return @{present=$false;path=$path}
                }
                if ($item.Count -ne 1 -or $item[0].Path -ne $path -or -not $item[0].EncryptData -or $item[0].Description -ne 'AngelAI department share') {exit 4}
                $rights = @(Get-SmbShareAccess -Name $n)
                $account = $g.SID.Translate([Security.Principal.NTAccount]).Value
                if ($rights.Count -ne 1 -or $rights[0].AccountName -ne $account -or $rights[0].AccessRight -ne 'Read' -or $rights[0].AccessControlType -ne 'Allow') { exit 4 }
                return @{present=$true;path=$path;encrypted=$true;access='Read';group=$a.group}
            }
            'baseline' {
                $pol = @(Get-GPO -All | Where-Object DisplayName -eq $n)
                if (-not $pol.Count) {return @{present=$false;linked=$false}}
                if ($pol.Count -ne 1 -or $pol[0].Description -ne 'AngelAI screen lock template') {exit 4}
                [xml]$report = Get-GPOReport -Guid $pol[0].Id -ReportType Xml
                $links = @($report.GPO.LinksTo | Where-Object { $_.SOMPath })
                $linked = 0
                foreach ($target in $targets) {
                    $link = @((Get-GPInheritance -Target $target).GpoLinks | Where-Object { $_.GpoId -eq $pol[0].Id })
                    if ($link.Count) {
                        if (-not $link[0].Enabled -or $link[0].Enforced) {exit 4}
                        $linked++
                    }
                }
                if ($links.Count -ne $linked) {exit 4}
                foreach ($key in $gpoValues.Keys) {
                    $val=Get-GPRegistryValue -Guid $pol[0].Id -Key $gpoKey -ValueName $key -ErrorAction SilentlyContinue
                    if (-not $val) {return @{present=$false;partial=$true}}
                    if ($val.Type -ne 'String' -or $val.Value -ne $gpoValues[$key]) {exit 4}
                }
                return @{present=($linked -eq $targets.Count);linked=($linked -gt 0);linkedOUs=$linked;idleSeconds=900;passwordOnResume=$true}
            }
            'inventory' {
                $script:stage = 'inventory.features'
                [Console]::Error.WriteLine("ANGEL_PROGRESS|inventory.features")
                $installed = @(Get-WindowsFeature -Name ([string[]]$roles.Values) | Where-Object Installed | ForEach-Object Name)
                $active = @($roles.Keys | Where-Object { $installed -contains $roles[$_] } | Sort-Object)
                $zones = @()
                if ($active -contains 'dns' -and -not $pending) {
                    $script:stage = 'inventory.zones'
                    [Console]::Error.WriteLine("ANGEL_PROGRESS|inventory.zones")
                    $zones = @(Get-DnsServerZone | Where-Object { $_.ZoneName -match '\.(test|example)$' -and $_.ZoneType -eq 'Primary' } | ForEach-Object ZoneName)
                }
                $script:stage = 'inventory.domain'
                [Console]::Error.WriteLine("ANGEL_PROGRESS|inventory.domain")
                $currentDomain = if ($dc) { $vm.Domain.ToLowerInvariant() } else { $null }
                $script:stage = 'inventory.boot'
                [Console]::Error.WriteLine("ANGEL_PROGRESS|inventory.boot")
                $boot = $os.LastBootUpTime.ToUniversalTime().Ticks.ToString()
                $script:stage = 'network.query'
                [Console]::Error.WriteLine("ANGEL_PROGRESS|network.query")
                # Avoid loading two additional PowerShell modules for every inventory.
                $links = @([System.Net.NetworkInformation.NetworkInterface]::GetAllNetworkInterfaces() | Where-Object {
                    $_.NetworkInterfaceType -ne 'Loopback' -and $_.OperationalStatus -eq 'Up'
                })
                $up = $links.Count
                $static = @(foreach ($link in $links) {
                    foreach ($ip in $link.GetIPProperties().UnicastAddresses) {
                        if ($ip.Address.AddressFamily -eq 'InterNetwork' -and $ip.PrefixOrigin -eq 'Manual' -and $ip.DuplicateAddressDetectionState -eq 'Preferred') {
                            $ip.Address.IPAddressToString
                        }
                    }
                })
                return @{staticIPv4=$static;adaptersUp=$up;server=$vm.Name;boot=$boot;build=$os.BuildNumber;roles=$active;domain=$currentDomain;zones=$zones;restart=$pending;operator=$who.Name}
            }
            'network' {
                $adapters = @(Get-NetAdapter)
                $dnsServers=@(Get-DnsClientServerAddress -AddressFamily IPv4 | ForEach-Object ServerAddresses)
                $manual=@(Get-NetIPAddress -AddressFamily IPv4 | Where-Object {$_.InterfaceIndex -ne 1 -and $_.PrefixOrigin -eq 'Manual'} | Select-Object IPAddress,PrefixLength,AddressState)
                return @{manual=$manual;dnsServers=$dnsServers;adapters=$adapters.Count;up=@($adapters | Where-Object Status -eq 'Up').Count;
                    ipv4=@(Get-NetIPAddress -AddressFamily IPv4 | Where-Object InterfaceIndex -ne 1).Count;
                    ipv6=@(Get-NetIPAddress -AddressFamily IPv6 | Where-Object InterfaceIndex -ne 1).Count}
            }
            'security' {
                $status = Get-MpComputerStatus
                return @{antivirus=$status.AntivirusEnabled;realTime=$status.RealTimeProtectionEnabled;signatureAgeDays=$status.AntivirusSignatureAge}
            }
            'certificates' {
                $certs = @(Get-ChildItem Cert:\LocalMachine\My)
                return @{machineCertificates=$certs.Count;expireWithin30Days=@($certs | Where-Object { $_.NotAfter -lt (Get-Date).AddDays(30) }).Count}
            }
            'backup_status' {
                if (-not (Get-WindowsFeature Windows-Server-Backup).Installed) { return @{installed=$false} }
                $summary = Get-WBSummary
                return @{installed=$true;lastResult=$summary.LastBackupResultHR;lastSuccessful=[string]$summary.LastSuccessfulBackupTime}
            }
            'permissions' {
                if (-not (Test-Path -LiteralPath $root)) { return @{folderExists=$false} }
                $acl = Get-Acl -LiteralPath $root
                return @{folderExists=$true;protected=$acl.AreAccessRulesProtected;accessRules=$acl.Access.Count}
            }
            'directory' { return @{domain=(Get-ADDomain).DNSRoot;mode=[string](Get-ADDomain).DomainMode} }
            'firewall' {
                $profiles = @{}
                foreach ($p in Get-NetFirewallProfile -PolicyStore ActiveStore) { $profiles[$p.Name]=[string]$p.Enabled }
                return $profiles
            }
            'role' {
                $feature = Get-WindowsFeature -Name $roles[$a.role]
                if (-not $feature -or $feature.InstallState -eq 'Removed') { exit 5 }
                return @{present=[bool]$feature.Installed;feature=$feature.Name}
            }
            'forest' {
                if ($vm.PartOfDomain -and (-not $dc -or (Get-ADDomain).DNSRoot -ne $domainName)) { exit 4 }
                if (-not $dc -and -not @(Get-NetIPAddress -AddressFamily IPv4 | Where-Object { $_.PrefixOrigin -eq 'Manual' -and $_.InterfaceIndex -ne 1 -and $_.AddressState -eq 'Preferred' }).Count) { exit 5 }
                if ($dc) {
                    $ad=Get-ADDomain
                    $forest=Get-ADForest
                    if ($ad.DNSRoot -ne $domainName -or $forest.RootDomain -ne $domainName -or (Get-Service NTDS).Status -ne 'Running') {exit 4}
                    return @{present=$true;domain=$ad.DNSRoot;forest=$forest.RootDomain;ntds='Running'}
                }
                return @{present=$false;domain=$domainName}
            }
            'ou' {
                $base = (Get-ADDomain).DistinguishedName
                $units = @(Get-ADOrganizationalUnit -Filter "Name -eq '$n'" -SearchBase $base -SearchScope OneLevel)
                return @{present=($units.Count -eq 1);root=$true}
            }
            'group' {
                $g = Get-ADGroup -Filter "SamAccountName -eq '$n'"
                if ($g -and $a.parent -and $g.DistinguishedName -ne ("CN="+$n+","+$pathArgs.Path)) { exit 4 }
                if ($g -and ($g.GroupScope -ne 'Global' -or $g.GroupCategory -ne 'Security')) { exit 4 }
                return @{present=[bool]$g;scope='Global'}
            }
            'user' {
                $u = Get-ADUser -Filter "SamAccountName -eq '$n'"
                if ($u -and $a.parent -and $u.DistinguishedName -ne ("CN="+$n+","+$pathArgs.Path)) { exit 4 }
                if ($u -and $u.Enabled) { exit 4 }
                return @{present=[bool]$u;enabled=$false}
            }
            'policy' {
                $policy = @(Get-GPO -All | Where-Object DisplayName -eq $n)
                if ($policy.Count) {
                    [xml]$report = Get-GPOReport -Guid $policy[0].Id -ReportType Xml
                    if ($report.GPO.LinksTo) { exit 4 }
                }
                return @{present=($policy.Count -eq 1);linked=$false}
            }
            'folder' {
                $path = Join-Path $root $n
                if ((Test-Path -LiteralPath $path) -and ((Get-Item -LiteralPath $path -Force).Attributes -band [IO.FileAttributes]::ReparsePoint)) { exit 4 }
                return @{present=(Test-Path -LiteralPath $path -PathType Container);path=$path}
            }
            'zone' {
                $zone = Get-DnsServerZone | Where-Object ZoneName -eq $domainName
                if ($zone -and $zone.ZoneType -ne 'Primary') { exit 4 }
                if ($dc -and $vm.Domain -eq $domainName) {
                    if (-not $zone -or -not $zone.IsDsIntegrated -or (Get-Service DNS).Status -ne 'Running') {exit 5}
                    $srv = @(Get-DnsServerResourceRecord -ZoneName $domainName -RRType SRV -Name '_ldap._tcp')
                    if (-not $srv.Count) {exit 5}
                    return @{present=$true;zone=$domainName;integrated=$true;ldapRecords=$srv.Count}
                }
                return @{present=[bool]$zone;zone=$domainName}
            }
            'record' {
                $records = @(Get-DnsServerResourceRecord -ZoneName $domainName -RRType A | Where-Object HostName -eq $n)
                if ($records.Count -and ($records.Count -ne 1 -or [string]$records[0].RecordData.IPv4Address -ne $a.ip)) { exit 4 }
                return @{present=($records.Count -eq 1);matches=$records.Count}
            }
            'scope' {
                $subnet = $a.start -replace '\.\d+$','.0'
                $addresses = @(Get-NetIPAddress -AddressFamily IPv4 | Where-Object { $_.PrefixOrigin -eq 'Manual' -and $_.PrefixLength -eq 24 -and $_.AddressState -eq 'Preferred' -and ($_.IPAddress -replace '\.\d+$','.0') -eq $subnet })
                if ($addresses.Count -ne 1) { exit 5 }
                $hostOctet=([ipaddress]$addresses[0].IPAddress).GetAddressBytes()[3]
                if ($hostOctet -ge ([ipaddress]$a.start).GetAddressBytes()[3] -and $hostOctet -le ([ipaddress]$a.end).GetAddressBytes()[3]) {exit 5}
                $scopes = @(Get-DhcpServerv4Scope | Where-Object { [string]$_.ScopeId -eq $subnet -or $_.Name -eq $n })
                if ($scopes.Count -gt 1) {exit 4}
                $scope = $scopes[0]
                if ($scope -and ($scope.Name -ne $n -or [string]$scope.StartRange -ne $a.start -or [string]$scope.EndRange -ne $a.end -or
                    [string]$scope.SubnetMask -ne '255.255.255.0')) { exit 4 }
                if ($domainName) {
                    if (-not $dc -or $vm.Domain -ne $domainName -or (Get-Service DHCPServer).Status -ne 'Running') {exit 5}
                    $ip = $addresses[0].IPAddress
                    $fqdn = $vm.Name+'.'+$vm.Domain
                    $bound = @(Get-DhcpServerv4Binding | Where-Object BindingState)
                    if ($bound.Count -ne 1 -or [string]$bound[0].IPAddress -ne $ip) {exit 5}
                    $auth = @(Get-DhcpServerInDC | Where-Object { $_.DnsName -eq $fqdn -or [string]$_.IPAddress -eq $ip })
                    if ($auth.Count -gt 1 -or ($auth.Count -and ($auth[0].DnsName -ne $fqdn -or [string]$auth[0].IPAddress -ne $ip))) {exit 4}
                    $configured = $false
                    if ($scope) {
                        $options = @(Get-DhcpServerv4OptionValue -ScopeId $subnet)
                        $dns = @($options | Where-Object OptionId -eq 6 | ForEach-Object Value)
                        $suffix = @($options | Where-Object OptionId -eq 15 | ForEach-Object Value)
                        if (($dns.Count -and ($dns -join ',') -ne $ip) -or ($suffix.Count -and ($suffix -join ',') -ne $domainName)) {exit 4}
                        $configured = ($dns.Count -eq 1 -and $suffix.Count -eq 1)
                    }
                    $active = $scope -and $scope.State -eq 'Active'
                    return @{present=($active -and $configured -and $auth.Count -eq 1);active=$active;authorized=($auth.Count -eq 1);configured=$configured;exists=[bool]$scope;subnet=$subnet;serverIP=$ip;fqdn=$fqdn}
                }
                if ($scope -and $scope.State -ne 'Inactive') {exit 4}
                return @{present=[bool]$scope;subnet=$subnet;active=$false}
            }
            'enable_firewall' {
                $enabled = @(Get-NetFirewallProfile -PolicyStore ActiveStore | Where-Object Enabled -eq 'True')
                return @{present=($enabled.Count -eq 3);profiles=$enabled.Count}
            }
            default { exit 5 }
        }
    }
    $state = Get-LabState
    if ($jobData.mode -eq 'inspect') { $stage = 'inventory.json'; [Console]::Error.WriteLine("ANGEL_PROGRESS|inventory.json"); $state | ConvertTo-Json -Compress -Depth 5; exit 0 }
    if ($jobData.mode -ne 'apply' -or $pending -or $state.present -ne $false) { exit 5 }
    $restart = $false
    switch ($kind) {
        'role' {
            $result = Install-WindowsFeature -Name $roles[$a.role] -IncludeManagementTools
            if (-not $result.Success) { exit 6 }
            $restart = $result.RestartNeeded -ne 'No'
        }
        'forest' {
            # Only the operator at the VM console handles the recovery password.
            $dsrm = Read-Host 'Enter a new Directory Services Restore Mode recovery password' -AsSecureString
            try {
                $params = @{DomainName=$domainName;InstallDNS=$true;SafeModeAdministratorPassword=$dsrm}
                $stage='promotion.check'
                $result = @(Test-ADDSForestInstallation @params)
                $failed = @($result | Where-Object { $_.Status -eq 'Error' })
                if ($failed.Count) {
                    $failed | Format-List Status,Message,Context,RebootRequired | Out-Host
                    throw (($failed | ForEach-Object Message) -join [Environment]::NewLine)
                }
                if (-not $result.Count) {throw 'No forest prerequisite result returned by Windows.'}
                $stage='promotion.install'
                $installed = Install-ADDSForest @params -NoRebootOnCompletion -Force
                if ($installed.Status -eq 'Error') {throw $installed.Message}
            } finally { $dsrm.Dispose() }
            exit 0
        }
        'roster' {
            $g=Get-DepartmentGroup
            for($i=1;$i -le [int]$a.count;$i++) {
                $login = '{0}-{1:000}' -f $a.parent,$i
                $u = Get-ADUser -Filter "SamAccountName -eq '$login'" -Properties MemberOf,Description
                if (-not $u) {
                    $u=New-ADUser -Name $login -SamAccountName $login -Enabled $false -Description 'AngelAI department account' -Path $pathArgs.Path -PassThru
                } elseif ($u.Enabled -or $u.Description -ne 'AngelAI department account' -or $u.DistinguishedName -ne ('CN='+$login+','+$pathArgs.Path)) {exit 4}
                if ($u.MemberOf -notcontains $g.DistinguishedName) {Add-ADGroupMember -Identity $g -Members $u}
            }
        }
        'share' {
            $g=Get-DepartmentGroup
            $account=$g.SID.Translate([Security.Principal.NTAccount]).Value
            $null=New-SmbShare -Name $n -Path (Join-Path $root $n) -Description 'AngelAI department share' -ReadAccess $account -EncryptData $true -FolderEnumerationMode AccessBased
        }
        'baseline' {
            $pol=Get-GPO -All | Where-Object DisplayName -eq $n
            if (-not $pol) { $pol=New-GPO -Name $n -Comment 'AngelAI screen lock template' }
            foreach($key in $gpoValues.Keys){
                $null=Set-GPRegistryValue -Guid $pol.Id -Key $gpoKey -ValueName $key -Type String -Value $gpoValues[$key]
            }
            foreach ($target in $targets) {
                if (-not @((Get-GPInheritance -Target $target).GpoLinks | Where-Object { $_.GpoId -eq $pol.Id }).Count) {
                    $null = New-GPLink -Guid $pol.Id -Target $target -LinkEnabled Yes -Enforced No
                }
            }
        }
        'ou' { New-ADOrganizationalUnit -Name $n -Path (Get-ADDomain).DistinguishedName -ProtectedFromAccidentalDeletion $true }
        'user' { New-ADUser -Name $n -SamAccountName $n -Enabled $false @pathArgs }
        'group' {
            if ($n -match '^lab[a-z0-9_-]+$') { $pathArgs.Description='AngelAI lab readers' }
            New-ADGroup -Name $n -SamAccountName $n -GroupScope Global -GroupCategory Security @pathArgs
        }
        'lab_cert' {
            $null=New-SelfSignedCertificate -Type SSLServerAuthentication -DnsName $domainName -FriendlyName 'AngelAI lab TLS' -CertStoreLocation 'Cert:\LocalMachine\My' -KeyExportPolicy NonExportable -KeyLength 2048 -NotAfter (Get-Date).AddDays(30)
        }
        'folder_read' {
            $path=Join-Path $root $n
            $acl=Get-Acl -LiteralPath $path
            $group=Get-ADGroup -Identity $a.group -Properties Description
            if ($group.Description -ne 'AngelAI lab readers') { exit 4 }
            $rule=New-Object Security.AccessControl.FileSystemAccessRule($group.SID,'Read','ContainerInherit,ObjectInherit','None','Allow')
            $acl.AddAccessRule($rule)
            Set-Acl -LiteralPath $path -AclObject $acl
        }
        'policy' { $null = New-GPO -Name $n }
        'folder' {
            if (-not (Test-Path -LiteralPath $root)) { $null = New-Item -ItemType Directory -Path $root }
            $null = New-Item -ItemType Directory -Path (Join-Path $root $n)
        }
        'zone' { Add-DnsServerPrimaryZone -Name $domainName -ZoneFile "$domainName.dns" -DynamicUpdate None }
        'record' { Add-DnsServerResourceRecordA -ZoneName $domainName -Name $n -IPv4Address $a.ip }
        'scope' {
            if (-not $state.exists) {
                Add-DhcpServerv4Scope -Name $n -StartRange $a.start -EndRange $a.end -SubnetMask '255.255.255.0' -State InActive
            }
            if ($domainName) {
                if (-not $state.configured) {
                    Set-DhcpServerv4OptionValue -ScopeId $state.subnet -DnsServer $state.serverIP -DnsDomain $domainName
                }
                if (-not $state.authorized) {
                    Add-DhcpServerInDC -DnsName $state.fqdn -IPAddress $state.serverIP
                }
                if (-not $state.active) {Set-DhcpServerv4Scope -ScopeId $state.subnet -State Active}
            }
        }
        'enable_firewall' { Set-NetFirewallProfile -Profile Domain,Private,Public -Enabled True }
        default { exit 5 }
    }
    @{restart=$restart} | ConvertTo-Json -Compress
} catch {
    $err = $_
    if ($kind -eq 'forest' -and $jobData.mode -eq 'apply') {
        Write-Host ("Forest setup stopped at {0}. Windows error {1} on line {2}" -f $stage,$err.FullyQualifiedErrorId,$err.InvocationInfo.ScriptLineNumber)
        Write-Host $err.Exception.Message
        $null = Read-Host 'Review Windows diagnostics, then press Enter'
    }
    $reason = 'runtime'
    if ($err.Exception -is [System.Management.Automation.CommandNotFoundException]) { $reason = 'missing' }
    elseif ($err.Exception -is [System.Management.Automation.PSSecurityException]) { $reason = 'policy' }
    elseif ($err.Exception -is [System.UnauthorizedAccessException] -or $err.CategoryInfo.Category -eq 'PermissionDenied') { $reason = 'denied' }
    elseif ($err.CategoryInfo.Category -eq 'InvalidOperation') { $reason = 'query' }
    Stop-LabCheck $stage 6 $err.InvocationInfo.ScriptLineNumber $reason
}
