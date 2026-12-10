Option Explicit
' 261209 AMD#1
Public Sub RankToday()
    Dim sh As Worksheet, source As Worksheet, rates As Worksheet
    Set sh = ThisWorkbook.Worksheets("当日推荐")
    Set source = ThisWorkbook.Worksheets("大区日价与收益")
    Set rates = ThisWorkbook.Worksheets("材料效率")
    Dim target As Date, window As Long, threshold As Double
    Dim result As Variant, sourceRows As Variant, rateRows As Variant
    Dim i As Long, j As Long, d As Date, days As Long, units As Double, gil As Double
    Dim name As String, hourly As Double, n As Long, qty() As Double
    sh.Range("A8:F150").ClearContents
    target = DateValue(sh.Range("B2").Value)
    window = sh.Range("B3").Value
    threshold = sh.Range("B4").Value
    If window < 1 Or window > 30 Or threshold < 0 Then Err.Raise 5, , "窗口应为1至30天，门槛应非负"
    sourceRows = source.Range("A2:F" & source.Cells(source.Rows.Count, 1).End(xlUp).Row).Value2
    rateRows = rates.Range("A2:B" & rates.Cells(rates.Rows.Count, 1).End(xlUp).Row).Value2
    ReDim result(1 To UBound(rateRows), 1 To 6)
    For i = 1 To UBound(rateRows)
        name = rateRows(i, 1)
        hourly = rateRows(i, 2)
        days = 0
        units = 0
        gil = 0
        ReDim qty(1 To window)
        For j = 1 To UBound(sourceRows)
            If sourceRows(j, 1) = name Then
                d = CDate(sourceRows(j, 2))
                If d >= target - window And d < target And sourceRows(j, 3) > 0 Then
                    days = days + 1
                    qty(DateDiff("d", target - window, d) + 1) = sourceRows(j, 4)
                    units = units + sourceRows(j, 4)
                    gil = gil + sourceRows(j, 5)
                End If
            End If
        Next j
        If days = window And units > 0 And hourly > 0 Then
            If Application.Median(qty) >= threshold Then
                n = n + 1
                result(n, 1) = name
                result(n, 2) = units
                result(n, 3) = gil / units
                result(n, 4) = hourly
                result(n, 5) = hourly * gil / units
                result(n, 6) = Application.Median(qty)
            End If
        End If
    Next i
    If n = 0 Then
        sh.Range("A8").Value = "没有符合前窗条件的材料"
        Exit Sub
    End If
    sh.Range("A8").Resize(UBound(rateRows), 6).Value2 = result
    sh.Range("A8:F" & 7 + n).Sort Key1:=sh.Range("E8"), Order1:=xlDescending, Key2:=sh.Range("A8"), Order2:=xlAscending, Header:=xlNo
End Sub
' Creates a retrospective table using the same forecasts shown on the front sheet.
Public Sub Backtest()
    Dim sh As Worksheet, bt As Worksheet, src As Worksheet, rt As Worksheet
    Set sh = ThisWorkbook.Worksheets("当日推荐")
    Set bt = ThisWorkbook.Worksheets("回测")
    Set src = ThisWorkbook.Worksheets("大区日价与收益")
    Set rt = ThisWorkbook.Worksheets("材料效率")
    Dim saved As Variant, data As Variant, t As Date, lo As Date, hi As Date
    Dim j As Long, k As Long, r As Long, last As Long, actual As Double, best As Double
    Dim predicted As String, winner As String, topHit As Boolean, found As Boolean
    saved = sh.Range("B2").Value
    data = src.Range("A2:F" & src.Cells(src.Rows.Count, 1).End(xlUp).Row).Value2
    lo = CDate(data(1, 2)): hi = lo
    For j = 1 To UBound(data)
        t = CDate(data(j, 2))
        If t < lo Then lo = t
        If t > hi Then hi = t
    Next j
    bt.Range("A2:H200").ClearContents
    r = 2
    For t = lo + CLng(sh.Range("B3").Value) To hi
        sh.Range("B2").Value = t
        RankToday
        last = sh.Cells(sh.Rows.Count, 5).End(xlUp).Row
        If last >= 8 Then
            predicted = sh.Range("A8").Value
            actual = 0: best = 0: winner = "": found = False
            For j = 1 To UBound(data)
                If CDate(data(j, 2)) = t And data(j, 4) > 0 Then
                    For k = 8 To last
                        If data(j, 1) = sh.Cells(k, 1).Value Then
                            Dim gross As Double
                            gross = CDbl(data(j, 6)) * CDbl(sh.Cells(k, 4).Value)
                            If k = 8 Then actual = gross: found = True
                            If gross > best Then best = gross: winner = data(j, 1): topHit = (k <= 10)
                            Exit For
                        End If
                    Next k
                End If
            Next j
            bt.Cells(r, 1).Value = t
            bt.Cells(r, 2).Value = predicted
            bt.Cells(r, 3).Value = sh.Range("E8").Value
            If found Then bt.Cells(r, 4).Value = actual
            bt.Cells(r, 5).Value = winner
            If best > 0 Then
                bt.Cells(r, 6).Value = best
                If found Then bt.Cells(r, 7).Value = actual / best
                bt.Cells(r, 8).Value = Abs(CInt(topHit))
            End If
            r = r + 1
        End If
    Next t
    sh.Range("B2").Value = saved
    RankToday
End Sub
