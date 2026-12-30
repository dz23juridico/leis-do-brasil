$ErrorActionPreference = 'Stop'
$root = (Get-Location).Path
$rawDir = Join-Path $root 'registros\oficial-ps'
$logPath = Join-Path $root 'registros\coleta-oficial-ps.jsonl'
New-Item -ItemType Directory -Force -Path $rawDir | Out-Null
$rows = Import-Csv (Join-Path $root 'dados\essenciais.csv')
$done = @{}
if (Test-Path $logPath) {
  Get-Content $logPath | ForEach-Object { if ($_){ $x=$_ | ConvertFrom-Json; if($x.status -eq 'ok'){$done[$x.urn]=$x} } }
}

function Candidate-Urls($row) {
  $n=$row.numero.Replace('.',''); $year=[int]$row.ano; $base='https://www.planalto.gov.br/ccivil_03'
  if($row.tipo -eq 'Constituição'){ return @("$base/constituicao/constituicao.htm") }
  $windows=@(@(1999,2002),@(2003,2006),@(2007,2010),@(2011,2014),@(2015,2018),@(2019,2022),@(2023,2026))
  if($row.tipo -eq 'lei'){
    $urls=@("$base/leis/l$n.htm","$base/leis/l${n}compilado.htm")
    foreach($w in $windows){if($year -ge $w[0] -and $year -le $w[1]){$urls=@("$base/_ato$($w[0])-$($w[1])/$year/lei/l$n.htm")+$urls}}
    return $urls
  }
  if($row.tipo -eq 'lei-complementar'){
    $urls=@("$base/leis/lcp/lcp$n.htm","$base/leis/lcp/lcp${n}compilada.htm")
    foreach($w in $windows){if($year -ge $w[0] -and $year -le $w[1]){$urls=@("$base/_ato$($w[0])-$($w[1])/$year/lei-complementar/lcp$n.htm")+$urls}}
    return $urls
  }
  if($row.tipo -eq 'decreto-lei'){ return @("$base/decreto-lei/del${n}compilado.htm","$base/decreto-lei/del$n.htm") }
  $windows=@(@(1999,2002),@(2003,2006),@(2007,2010),@(2011,2014),@(2015,2018),@(2019,2022),@(2023,2026))
  $urls=@("$base/decreto/d$n.htm")
  foreach($w in $windows){if($year -ge $w[0] -and $year -le $w[1]){$urls=@("$base/_ato$($w[0])-$($w[1])/$year/decreto/d$n.htm")+$urls}}
  return $urls
}

function Extract-Text([string]$content) {
  $content=[regex]::Replace($content,'(?is)<(script|style|noscript)\b.*?</\1>',' ')
  $content=[regex]::Replace($content,'(?i)<(br|p|div|h[1-6]|li|tr)[^>]*>','`n')
  $content=[regex]::Replace($content,'<[^>]+>',' ')
  $content=[System.Net.WebUtility]::HtmlDecode($content).Replace([char]0xA0,' ')
  return (($content -split "`r?`n" | ForEach-Object { ([regex]::Replace($_,'\s+',' ')).Trim() } | Where-Object {$_}) -join "`n")
}

$ok=0; $fail=0
foreach($row in $rows){
  if($done.ContainsKey($row.urn)){$ok++; continue}
  $found=$null; $errors=@()
  foreach($url in (Candidate-Urls $row)){
    for($attempt=1;$attempt -le 2;$attempt++){
      try {
        $response=Invoke-WebRequest -Uri $url -Headers @{UserAgent='leis-do-brasil/1.0'} -TimeoutSec 30
        $text=Extract-Text $response.Content
        if($response.StatusCode -ne 200 -or $text.Length -lt 300 -or $text -notmatch '(?m)Art\.\s*\d+') { $errors += "${url}:texto_invalido"; break }
        $stem=($row.slug -replace '[^a-z0-9-]','').ToLower(); $htmlPath=Join-Path $rawDir "$stem.html"; $textPath=Join-Path $rawDir "$stem.txt"
        [IO.File]::WriteAllText($htmlPath,$response.Content,(New-Object Text.UTF8Encoding($false))); [IO.File]::WriteAllText($textPath,$text,(New-Object Text.UTF8Encoding($false)))
        $rawHash=(Get-FileHash $htmlPath -Algorithm SHA256).Hash; $textHash=(Get-FileHash $textPath -Algorithm SHA256).Hash
        $found=[ordered]@{urn=$row.urn;url=$url;status='ok';bytes=(Get-Item $htmlPath).Length;sha256=$rawHash;text_sha256=$textHash;coletado_em=(Get-Date -Format s);artigos=([regex]::Matches($text,'(?m)^Art\.\s*\d+')).Count}
        break
      } catch { $errors += "${url}:$($_.Exception.Message)"; if($attempt -eq 1){Start-Sleep -Seconds 30} }
    }
    if($found){break}
    Start-Sleep -Milliseconds 1050
  }
  if($found){$found|ConvertTo-Json -Compress|Add-Content -Encoding utf8 $logPath; $ok++}else{$fail++; [ordered]@{urn=$row.urn;status='falha';erros=$errors;coletado_em=(Get-Date -Format s)}|ConvertTo-Json -Compress|Add-Content -Encoding utf8 $logPath; Write-Output "FALHA=$($row.numero)/$($row.ano)"}
}
Write-Output "OK=$ok"; Write-Output "FALHAS=$fail"; Write-Output "TOTAL=$($rows.Count)"
