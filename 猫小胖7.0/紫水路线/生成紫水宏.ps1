# 261210 AMD#1
$ErrorActionPreference='Stop'
Set-Location $PSScriptRoot
$x=New-Object -Com Excel.Application
$x.DisplayAlerts=$false
try {
$w=$x.Workbooks.Open((Resolve-Path '../猫小胖每日采集推荐.xlsm').Path,0,$true)
$d=$w.Sheets('大区日价与收益')
$d.Name='紫水日行情'
$module=$w.VBProject.VBComponents|Where-Object {$_.Type -eq 1}|Select-Object -First 1
$cm=$module.CodeModule
$code=$cm.Lines(1,$cm.CountOfLines).Replace('大区日价与收益','紫水日行情')
$cm.DeleteLines(1,$cm.CountOfLines)
$cm.AddFromString($code)
function PutCsv($sh,$file,$numericCols){
$rows=@(Import-Csv -LiteralPath $file);$keys=@($rows[0].psobject.Properties.Name)
$values=New-Object 'object[,]' ($rows.Count+1),$keys.Count
for($k=0;$k -lt $keys.Count;$k++){$values[0,$k]=$keys[$k]}
for($i=0;$i -lt $rows.Count;$i++){for($j=0;$j -lt $keys.Count;$j++){
$v=$rows[$i].($keys[$j]);if($v -ne '' -and $keys[$j] -in $numericCols){$v=[double]::Parse($v,[Globalization.CultureInfo]::InvariantCulture)}
$values[($i+1),$j]=$v}}
$sh.Cells.ClearContents();$sh.Range('A1').Resize($rows.Count+1,$keys.Count).Value2=$values;$sh.Columns.AutoFit()|Out-Null
}
PutCsv $d 紫水日行情.csv @('笔数','件数','成交额','加权单价')
$rt=$w.Sheets('材料效率')
$rt.Range('C1').Value2='五点循环情景'
$i=2
foreach($r in (Import-Csv 路线效率.csv)){$rt.Cells.Item($i,1)=$r.材料;$rt.Cells.Item($i,2).Formula=$r.新版件每小时;$rt.Cells.Item($i,3)='Revisit 5% / 候选策略最优';$i++}
foreach($name in @('五点闭环','技能策略','路线效率')){
$sh=$w.Worksheets.Add();$sh.Name=$name
PutCsv $sh ($name+'.csv') @('顺序','世界X','高度Y','世界Z','到下一点直距','飞行秒','件每小时','旧版件每小时','新版件每小时','增幅')}
$s=$w.Sheets('当日推荐')
$s.Range('A5').Value2='紫水栈桥 · 前3日量价 × 五点路线件/h'
$s.Activate()
foreach($btn in $s.Buttons()){$btn.OnAction=if($btn.Caption -eq '刷新当日推荐'){'RankToday'}else{'Backtest'}}
$x.Run("'"+$w.Name+"'!Backtest")
$dest=Join-Path $PSScriptRoot '紫水路线采集推荐.xlsm'
$w.SaveAs($dest,52);$w.Close($false)
$w=$x.Workbooks.Open($dest,0,$true);$x.Run("'"+$w.Name+"'!RankToday")
}finally{if($w){$w.Close($false)};$x.Quit()}
