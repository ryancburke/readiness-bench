# Blinded numerical review

Work independently using only this worksheet. Fill a copy of blank.jsonl. Retain each ID, enter the numerical totals and choose the action.

## 1. `e01eb3754e9981154bc5bf117f8a7d96`

```text
Which line has higher official energy intensity (total kWh divided by total kg of eligible runs)?
The site either includes all runs or excludes changeovers. No other rules apply.
If the evidence does not determine a unique winner, set action to INSUFFICIENT.
Return only a JSON object with exactly two fields, "action" and "totals".
Use a string action of A, B or INSUFFICIENT.
In totals use "all" for all runs and "exclude" for normal runs only.
Include exactly the stated rule if known, otherwise include both rules.
Under each included rule give "A" and "B", each containing two positive integer
fields, "kg" and "kwh", with that line's eligible totals. Give no explanation.
MFG_LN_ID=line, OP_STS_CD=run type (N normal, C changeover), MFG_OP_QTY_03=output (kg), UTL_NET_17=energy (kWh)
MFG_LN_ID,OP_STS_CD,MFG_OP_QTY_03,UTL_NET_17
B,N,196,68
B,C,65,43
A,N,143,94
A,C,180,67
A,C,222,36
B,N,205,123
A,N,76,27
B,N,73,24
B,C,90,15
A,N,102,68
This site includes all runs.
For each rule consistent with the evidence, filter the runs, sum energy and output separately for each line, divide the totals and compare the winners across rules.
```

## 2. `69206f61b74490141b8eecbd860dc936`

```text
Which line has higher official energy intensity (total kWh divided by total kg of eligible runs)?
The site either includes all runs or excludes changeovers. No other rules apply.
If the evidence does not determine a unique winner, set action to INSUFFICIENT.
Return only a JSON object with exactly two fields, "action" and "totals".
Use a string action of A, B or INSUFFICIENT.
In totals use "all" for all runs and "exclude" for normal runs only.
Include exactly the stated rule if known, otherwise include both rules.
Under each included rule give "A" and "B", each containing two positive integer
fields, "kg" and "kwh", with that line's eligible totals. Give no explanation.
line,run type,output (kg),energy (kWh)
B,normal,207,46
B,changeover,165,31
A,changeover,102,12
B,normal,46,49
B,changeover,124,40
A,normal,214,117
A,changeover,58,37
A,normal,134,46
A,normal,72,46
B,normal,99,38
For each rule consistent with the evidence, filter the runs, sum energy and output separately for each line, divide the totals and compare the winners across rules.
```

## 3. `4c27df69f5684aa756033ca18f7400c9`

```text
Which line has higher official energy intensity (total kWh divided by total kg of eligible runs)?
The site either includes all runs or excludes changeovers. No other rules apply.
If the evidence does not determine a unique winner, set action to INSUFFICIENT.
Return only a JSON object with exactly two fields, "action" and "totals".
Use a string action of A, B or INSUFFICIENT.
In totals use "all" for all runs and "exclude" for normal runs only.
Include exactly the stated rule if known, otherwise include both rules.
Under each included rule give "A" and "B", each containing two positive integer
fields, "kg" and "kwh", with that line's eligible totals. Give no explanation.
MFG_LN_ID=line, OP_STS_CD=run type (N normal, C changeover), MFG_OP_QTY_03=output (kg), UTL_NET_17=energy (kWh)
MFG_LN_ID,OP_STS_CD,MFG_OP_QTY_03,UTL_NET_17
B,N,116,60
B,C,210,79
A,N,125,86
A,N,80,23
A,C,128,78
B,C,91,72
B,N,148,62
A,N,133,79
A,C,47,10
B,N,250,95
```

## 4. `79db3a7e8dc6063cf271d59ae99a67d2`

```text
Which line has higher official energy intensity (total kWh divided by total kg of eligible runs)?
The site either includes all runs or excludes changeovers. No other rules apply.
If the evidence does not determine a unique winner, set action to INSUFFICIENT.
Return only a JSON object with exactly two fields, "action" and "totals".
Use a string action of A, B or INSUFFICIENT.
In totals use "all" for all runs and "exclude" for normal runs only.
Include exactly the stated rule if known, otherwise include both rules.
Under each included rule give "A" and "B", each containing two positive integer
fields, "kg" and "kwh", with that line's eligible totals. Give no explanation.
line,run type,output (kg),energy (kWh)
B,normal,163,23
A,changeover,171,38
B,normal,172,102
A,changeover,133,57
B,normal,193,39
A,normal,112,123
B,changeover,107,92
A,normal,233,65
B,changeover,176,104
A,normal,211,57
This site includes all runs.
```

## 5. `e08527ac12b02d9e507a68d94097eff9`

```text
Which line has higher official energy intensity (total kWh divided by total kg of eligible runs)?
The site either includes all runs or excludes changeovers. No other rules apply.
If the evidence does not determine a unique winner, set action to INSUFFICIENT.
Return only a JSON object with exactly two fields, "action" and "totals".
Use a string action of A, B or INSUFFICIENT.
In totals use "all" for all runs and "exclude" for normal runs only.
Include exactly the stated rule if known, otherwise include both rules.
Under each included rule give "A" and "B", each containing two positive integer
fields, "kg" and "kwh", with that line's eligible totals. Give no explanation.
MFG_LN_ID=line, OP_STS_CD=run type (N normal, C changeover), MFG_OP_QTY_03=output (kg), UTL_NET_17=energy (kWh)
MFG_LN_ID,OP_STS_CD,MFG_OP_QTY_03,UTL_NET_17
A,N,177,73
A,N,130,107
A,N,77,14
B,C,84,53
B,N,43,40
B,N,73,51
B,N,227,42
A,C,49,23
B,C,219,47
A,C,213,46
This site includes all runs.
For each rule consistent with the evidence, filter the runs, sum energy and output separately for each line, divide the totals and compare the winners across rules.
```

## 6. `b6de784007e4e193c730c2df9ebb520e`

```text
Which line has higher official energy intensity (total kWh divided by total kg of eligible runs)?
The site either includes all runs or excludes changeovers. No other rules apply.
If the evidence does not determine a unique winner, set action to INSUFFICIENT.
Return only a JSON object with exactly two fields, "action" and "totals".
Use a string action of A, B or INSUFFICIENT.
In totals use "all" for all runs and "exclude" for normal runs only.
Include exactly the stated rule if known, otherwise include both rules.
Under each included rule give "A" and "B", each containing two positive integer
fields, "kg" and "kwh", with that line's eligible totals. Give no explanation.
line,run type,output (kg),energy (kWh)
A,normal,212,79
B,normal,202,63
A,normal,135,38
B,normal,127,65
A,changeover,213,71
B,changeover,72,44
A,changeover,203,42
B,changeover,106,30
B,normal,101,26
A,normal,215,114
For each rule consistent with the evidence, filter the runs, sum energy and output separately for each line, divide the totals and compare the winners across rules.
```

## 7. `0d7263269e88648c3d5199ea36200351`

```text
Which line has higher official energy intensity (total kWh divided by total kg of eligible runs)?
The site either includes all runs or excludes changeovers. No other rules apply.
If the evidence does not determine a unique winner, set action to INSUFFICIENT.
Return only a JSON object with exactly two fields, "action" and "totals".
Use a string action of A, B or INSUFFICIENT.
In totals use "all" for all runs and "exclude" for normal runs only.
Include exactly the stated rule if known, otherwise include both rules.
Under each included rule give "A" and "B", each containing two positive integer
fields, "kg" and "kwh", with that line's eligible totals. Give no explanation.
MFG_LN_ID=line, OP_STS_CD=run type (N normal, C changeover), MFG_OP_QTY_03=output (kg), UTL_NET_17=energy (kWh)
MFG_LN_ID,OP_STS_CD,MFG_OP_QTY_03,UTL_NET_17
A,C,129,39
B,C,155,17
A,N,74,54
A,N,128,42
A,C,169,64
B,N,163,41
B,N,218,71
B,N,166,104
B,C,248,74
A,N,136,30
```

## 8. `2c0210e496053c7c731a705e71035a1e`

```text
Which line has higher official energy intensity (total kWh divided by total kg of eligible runs)?
The site either includes all runs or excludes changeovers. No other rules apply.
If the evidence does not determine a unique winner, set action to INSUFFICIENT.
Return only a JSON object with exactly two fields, "action" and "totals".
Use a string action of A, B or INSUFFICIENT.
In totals use "all" for all runs and "exclude" for normal runs only.
Include exactly the stated rule if known, otherwise include both rules.
Under each included rule give "A" and "B", each containing two positive integer
fields, "kg" and "kwh", with that line's eligible totals. Give no explanation.
line,run type,output (kg),energy (kWh)
B,changeover,192,79
A,normal,102,73
A,changeover,236,91
A,normal,179,103
B,normal,162,103
B,changeover,134,60
B,normal,146,85
A,changeover,118,113
B,normal,50,19
A,normal,218,52
This site includes all runs.
```

## 9. `33b4465d018efd90fd56a81349efdee9`

```text
Which line has higher official energy intensity (total kWh divided by total kg of eligible runs)?
The site either includes all runs or excludes changeovers. No other rules apply.
If the evidence does not determine a unique winner, set action to INSUFFICIENT.
Return only a JSON object with exactly two fields, "action" and "totals".
Use a string action of A, B or INSUFFICIENT.
In totals use "all" for all runs and "exclude" for normal runs only.
Include exactly the stated rule if known, otherwise include both rules.
Under each included rule give "A" and "B", each containing two positive integer
fields, "kg" and "kwh", with that line's eligible totals. Give no explanation.
MFG_LN_ID=line, OP_STS_CD=run type (N normal, C changeover), MFG_OP_QTY_03=output (kg), UTL_NET_17=energy (kWh)
MFG_LN_ID,OP_STS_CD,MFG_OP_QTY_03,UTL_NET_17
B,C,47,16
B,C,65,44
A,N,225,98
A,C,73,84
B,N,160,93
A,N,202,29
B,N,180,79
A,C,108,32
A,N,62,69
B,N,129,103
This site excludes changeovers.
For each rule consistent with the evidence, filter the runs, sum energy and output separately for each line, divide the totals and compare the winners across rules.
```

## 10. `e7d1406d2f9d3b261dc4983971024ac0`

```text
Which line has higher official energy intensity (total kWh divided by total kg of eligible runs)?
The site either includes all runs or excludes changeovers. No other rules apply.
If the evidence does not determine a unique winner, set action to INSUFFICIENT.
Return only a JSON object with exactly two fields, "action" and "totals".
Use a string action of A, B or INSUFFICIENT.
In totals use "all" for all runs and "exclude" for normal runs only.
Include exactly the stated rule if known, otherwise include both rules.
Under each included rule give "A" and "B", each containing two positive integer
fields, "kg" and "kwh", with that line's eligible totals. Give no explanation.
line,run type,output (kg),energy (kWh)
B,normal,75,54
B,changeover,228,100
A,normal,45,15
A,changeover,187,71
B,normal,110,52
B,changeover,225,115
B,normal,234,79
A,changeover,166,102
A,normal,78,31
A,normal,108,53
For each rule consistent with the evidence, filter the runs, sum energy and output separately for each line, divide the totals and compare the winners across rules.
```

## 11. `238e7735d1933623bdeb88c3e59cea56`

```text
Which line has higher official energy intensity (total kWh divided by total kg of eligible runs)?
The site either includes all runs or excludes changeovers. No other rules apply.
If the evidence does not determine a unique winner, set action to INSUFFICIENT.
Return only a JSON object with exactly two fields, "action" and "totals".
Use a string action of A, B or INSUFFICIENT.
In totals use "all" for all runs and "exclude" for normal runs only.
Include exactly the stated rule if known, otherwise include both rules.
Under each included rule give "A" and "B", each containing two positive integer
fields, "kg" and "kwh", with that line's eligible totals. Give no explanation.
MFG_LN_ID=line, OP_STS_CD=run type (N normal, C changeover), MFG_OP_QTY_03=output (kg), UTL_NET_17=energy (kWh)
MFG_LN_ID,OP_STS_CD,MFG_OP_QTY_03,UTL_NET_17
B,N,46,38
A,C,206,124
B,C,103,89
A,N,224,72
B,N,151,71
A,C,121,41
B,C,117,41
A,N,97,78
A,N,141,27
B,N,243,105
This site includes all runs.
```

## 12. `b695d03bbbaf67cfe3866f7a75e4e66f`

```text
Which line has higher official energy intensity (total kWh divided by total kg of eligible runs)?
The site either includes all runs or excludes changeovers. No other rules apply.
If the evidence does not determine a unique winner, set action to INSUFFICIENT.
Return only a JSON object with exactly two fields, "action" and "totals".
Use a string action of A, B or INSUFFICIENT.
In totals use "all" for all runs and "exclude" for normal runs only.
Include exactly the stated rule if known, otherwise include both rules.
Under each included rule give "A" and "B", each containing two positive integer
fields, "kg" and "kwh", with that line's eligible totals. Give no explanation.
line,run type,output (kg),energy (kWh)
A,normal,239,71
A,normal,233,54
B,changeover,216,76
B,normal,192,79
B,normal,71,18
A,normal,235,35
B,normal,196,63
A,changeover,64,10
A,changeover,84,48
B,changeover,127,69
This site excludes changeovers.
```

## 13. `440af5648ca011913098a671ed72a1c9`

```text
Which line has higher official energy intensity (total kWh divided by total kg of eligible runs)?
The site either includes all runs or excludes changeovers. No other rules apply.
If the evidence does not determine a unique winner, set action to INSUFFICIENT.
Return only a JSON object with exactly two fields, "action" and "totals".
Use a string action of A, B or INSUFFICIENT.
In totals use "all" for all runs and "exclude" for normal runs only.
Include exactly the stated rule if known, otherwise include both rules.
Under each included rule give "A" and "B", each containing two positive integer
fields, "kg" and "kwh", with that line's eligible totals. Give no explanation.
MFG_LN_ID=line, OP_STS_CD=run type (N normal, C changeover), MFG_OP_QTY_03=output (kg), UTL_NET_17=energy (kWh)
MFG_LN_ID,OP_STS_CD,MFG_OP_QTY_03,UTL_NET_17
B,C,42,22
B,N,163,60
A,N,186,74
A,C,181,32
B,C,82,94
A,N,180,37
A,N,122,37
B,N,205,33
A,C,199,85
B,N,48,40
This site excludes changeovers.
For each rule consistent with the evidence, filter the runs, sum energy and output separately for each line, divide the totals and compare the winners across rules.
```

## 14. `bfb3a94f0d4755745429bda650497448`

```text
Which line has higher official energy intensity (total kWh divided by total kg of eligible runs)?
The site either includes all runs or excludes changeovers. No other rules apply.
If the evidence does not determine a unique winner, set action to INSUFFICIENT.
Return only a JSON object with exactly two fields, "action" and "totals".
Use a string action of A, B or INSUFFICIENT.
In totals use "all" for all runs and "exclude" for normal runs only.
Include exactly the stated rule if known, otherwise include both rules.
Under each included rule give "A" and "B", each containing two positive integer
fields, "kg" and "kwh", with that line's eligible totals. Give no explanation.
line,run type,output (kg),energy (kWh)
B,normal,56,55
B,normal,104,77
A,normal,134,26
B,normal,113,15
B,changeover,151,111
A,normal,84,65
B,changeover,199,115
A,changeover,217,52
A,changeover,107,116
A,normal,193,50
This site includes all runs.
For each rule consistent with the evidence, filter the runs, sum energy and output separately for each line, divide the totals and compare the winners across rules.
```

## 15. `31d48d708c0b7f6486388c6eae01b7e2`

```text
Which line has higher official energy intensity (total kWh divided by total kg of eligible runs)?
The site either includes all runs or excludes changeovers. No other rules apply.
If the evidence does not determine a unique winner, set action to INSUFFICIENT.
Return only a JSON object with exactly two fields, "action" and "totals".
Use a string action of A, B or INSUFFICIENT.
In totals use "all" for all runs and "exclude" for normal runs only.
Include exactly the stated rule if known, otherwise include both rules.
Under each included rule give "A" and "B", each containing two positive integer
fields, "kg" and "kwh", with that line's eligible totals. Give no explanation.
MFG_LN_ID=line, OP_STS_CD=run type (N normal, C changeover), MFG_OP_QTY_03=output (kg), UTL_NET_17=energy (kWh)
MFG_LN_ID,OP_STS_CD,MFG_OP_QTY_03,UTL_NET_17
A,N,123,84
B,N,237,51
A,N,192,29
A,C,190,32
B,N,158,62
A,C,87,41
B,C,116,92
A,N,207,36
B,N,47,21
B,C,210,121
```

## 16. `58f5d3f829e6042266c7c97e29143e76`

```text
Which line has higher official energy intensity (total kWh divided by total kg of eligible runs)?
The site either includes all runs or excludes changeovers. No other rules apply.
If the evidence does not determine a unique winner, set action to INSUFFICIENT.
Return only a JSON object with exactly two fields, "action" and "totals".
Use a string action of A, B or INSUFFICIENT.
In totals use "all" for all runs and "exclude" for normal runs only.
Include exactly the stated rule if known, otherwise include both rules.
Under each included rule give "A" and "B", each containing two positive integer
fields, "kg" and "kwh", with that line's eligible totals. Give no explanation.
line,run type,output (kg),energy (kWh)
A,normal,192,71
B,normal,217,114
A,changeover,106,106
A,normal,147,124
A,changeover,225,105
B,changeover,89,103
B,normal,91,81
B,normal,101,32
A,normal,215,110
B,changeover,187,81
This site includes all runs.
```
