# Traduz os textos que ficam no código do jogo (Assembly-CSharp.dll), com o Mono.Cecil.
# Chamado pelo instalador; não precisa rodar à mão.
param([string]$Cecil, [string]$Origem, [string]$Destino, [string]$Managed, [string]$Mapa, [string]$Nomes)
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [Text.Encoding]::UTF8
Add-Type -Path $Cecil
$sha = [System.Security.Cryptography.SHA1]::Create()
function Chave([string]$s) { (-join ($sha.ComputeHash([Text.Encoding]::UTF8.GetBytes($s)) | ForEach-Object { $_.ToString('x2') })).Substring(0, 16) }

# mapa: { "Tipo::Metodo#n": { "<hash do inglês>": "português" } }
$raw = [IO.File]::ReadAllText($Mapa, [Text.Encoding]::UTF8) | ConvertFrom-Json
$map = @{}
foreach ($pr in $raw.PSObject.Properties) {
  $d = @{}
  foreach ($par in $pr.Value.PSObject.Properties) { $d[$par.Name] = [string]$par.Value }
  $map[$pr.Name] = $d
}
$rp = New-Object Mono.Cecil.DefaultAssemblyResolver
$rp.AddSearchDirectory($Managed)
$p = New-Object Mono.Cecil.ReaderParameters; $p.AssemblyResolver = $rp
$a = [Mono.Cecil.AssemblyDefinition]::ReadAssembly($Origem, $p)
$mod = $a.MainModule
$OC = [Mono.Cecil.Cil.OpCodes]

# "<nome>'s House" vira "Casa de <nome>" (o texto fixo passa para antes do nome)
function Patch-Casa($typeName, $methodName, $orig, $back) {
  $ty = $mod.GetTypes() | Where-Object { $_.FullName -eq $typeName }
  $m = $ty.Methods | Where-Object { $_.Name -eq $methodName }
  $il = $m.Body.GetILProcessor(); $ins = $m.Body.Instructions
  $k = -1
  for ($j = 0; $j -lt $ins.Count; $j++) { if ($ins[$j].OpCode.Code -eq 'Ldstr' -and [string]$ins[$j].Operand -eq $orig) { $k = $j; break } }
  if ($k -lt 0) { Write-Output "aviso: '$orig' não encontrado em $typeName.$methodName"; return }
  $start = $ins[$k - $back]
  if ($start.OpCode.Code -ne 'Ldarg_0') { Write-Output "aviso: código inesperado em $typeName.$methodName"; return }
  $suffix = $ins[$k]
  $il.InsertBefore($start, $il.Create($OC::Ldstr, "Casa de "))
  $il.Remove($suffix)
}
Patch-Casa "ContextMenuHouse" "Refresh" "'s House" 5
Patch-Casa "HouseFlockObject" "MouseEnter" "'s house" 4

# Nomes que aparecem no texto flutuante (HoverText.Show): traduz na hora de mostrar e troca "Lv" por "Nv"
$nomesLinhas = [IO.File]::ReadAllLines($Nomes, [Text.Encoding]::UTF8)
$tp = New-Object Mono.Cecil.TypeDefinition("", "Dl9Pt", ([Mono.Cecil.TypeAttributes]1048961), $mod.TypeSystem.Object)
$mod.Types.Add($tp)
$dt = [System.Collections.Generic.Dictionary[string,string]]
$dictRef = $mod.ImportReference($dt)
$fld = New-Object Mono.Cecil.FieldDefinition("d", ([Mono.Cecil.FieldAttributes]22), $dictRef)
$tp.Fields.Add($fld)
$ctorRef = $mod.ImportReference($dt.GetConstructor(@()))
$setItem = $mod.ImportReference($dt.GetMethod("set_Item"))
$tryGet = $mod.ImportReference($dt.GetMethod("TryGetValue"))
$replRef = $mod.ImportReference([string].GetMethod("Replace", [type[]]@([string], [string])))
$cctor = New-Object Mono.Cecil.MethodDefinition(".cctor", ([Mono.Cecil.MethodAttributes]6289), $mod.TypeSystem.Void)
$tp.Methods.Add($cctor)
$il = $cctor.Body.GetILProcessor()
$il.Emit($OC::Newobj, $ctorRef); $il.Emit($OC::Stsfld, $fld)
foreach ($ln in $nomesLinhas) {
  $c = $ln.Split("`t"); if ($c.Count -lt 2) { continue }
  $il.Emit($OC::Ldsfld, $fld); $il.Emit($OC::Ldstr, [string]$c[0]); $il.Emit($OC::Ldstr, [string]$c[1]); $il.Emit($OC::Callvirt, $setItem)
}
$il.Emit($OC::Ret)
$mT = New-Object Mono.Cecil.MethodDefinition("T", ([Mono.Cecil.MethodAttributes]150), $mod.TypeSystem.String)
$mT.Parameters.Add((New-Object Mono.Cecil.ParameterDefinition($mod.TypeSystem.String)))
$tp.Methods.Add($mT)
$rv = New-Object Mono.Cecil.Cil.VariableDefinition($mod.TypeSystem.String)
$mT.Body.Variables.Add($rv); $mT.Body.InitLocals = $true
$il = $mT.Body.GetILProcessor()
$lret = $il.Create($OC::Ldarg_0)
$il.Emit($OC::Ldarg_0); $il.Emit($OC::Brfalse_S, $lret)
$il.Emit($OC::Ldsfld, $fld); $il.Emit($OC::Ldarg_0); $il.Emit($OC::Ldloca_S, $rv); $il.Emit($OC::Callvirt, $tryGet)
$il.Emit($OC::Brfalse_S, $lret); $il.Emit($OC::Ldloc_0); $il.Emit($OC::Ret)
$il.Append($lret); $il.Emit($OC::Ret)
$mL = New-Object Mono.Cecil.MethodDefinition("L", ([Mono.Cecil.MethodAttributes]150), $mod.TypeSystem.String)
$mL.Parameters.Add((New-Object Mono.Cecil.ParameterDefinition($mod.TypeSystem.String)))
$tp.Methods.Add($mL)
$il = $mL.Body.GetILProcessor()
$lr2 = $il.Create($OC::Ldarg_0)
$il.Emit($OC::Ldarg_0); $il.Emit($OC::Brfalse_S, $lr2)
$il.Emit($OC::Ldarg_0); $il.Emit($OC::Ldstr, "Lv"); $il.Emit($OC::Ldstr, "Nv"); $il.Emit($OC::Callvirt, $replRef); $il.Emit($OC::Ret)
$il.Append($lr2); $il.Emit($OC::Ret)
$show = ($mod.GetTypes() | Where-Object { $_.FullName -eq "HoverText" }).Methods | Where-Object { $_.Name -eq "Show" }
if ($show) {
  $il = $show.Body.GetILProcessor()
  $first = $show.Body.Instructions[0]
  $il.InsertBefore($first, $il.Create($OC::Ldarg_2))
  $il.InsertBefore($first, $il.Create($OC::Call, [Mono.Cecil.MethodReference]$mT))
  $il.InsertBefore($first, $il.Create($OC::Starg_S, [Mono.Cecil.ParameterDefinition]$show.Parameters[2]))
  $ins2 = $show.Body.Instructions
  for ($j = 2; $j -lt $ins2.Count; $j++) {
    $x = $ins2[$j]
    if ($x.OpCode.Code -eq 'Call' -and $x.Operand.Name -eq 'Concat' -and $ins2[$j-1].OpCode.Code -eq 'Stelem_Ref' -and $ins2[$j-2].OpCode.Code -eq 'Ldarg_3') {
      $il.InsertAfter($ins2[$j-2], $il.Create($OC::Call, [Mono.Cecil.MethodReference]$mL)); break
    }
  }
}

# textos do código, casando pelo método e pela ordem de cada texto dentro dele
$feitas = 0
foreach ($ty in $mod.GetTypes()) { foreach ($m in $ty.Methods) {
  if (-not $m.HasBody) { continue }
  $i = 0
  foreach ($ins in $m.Body.Instructions) {
    if ($ins.OpCode.Code -eq 'Ldstr') {
      $id = "$($ty.FullName)::$($m.Name)#$i"
      if ($map.ContainsKey($id)) {
        $h = Chave ([string]$ins.Operand)
        if ($map[$id].ContainsKey($h)) { $ins.Operand = $map[$id][$h]; $feitas++ }
      }
      $i++
    } } } }
$a.Write($Destino)
$a.Dispose()
Write-Output "$feitas textos do código do jogo"
