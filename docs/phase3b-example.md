# Phase 3B · One site in all four representations

This is the first numbered site in the frozen design. The four excerpts
are the exact user messages for the supplied-policy, goal-only condition.
No model responses or reference answers are included. Each live request
receives only its own message. The model's native chat template is added
at dispatch.

Follow the assignment dates when matching meter readings to production
lines. These introductory notes and the headings below are for readers
of this document only.

## R0 · Coded extracts and dictionary

~~~text
Which production line has the higher official energy intensity (total eligible kWh divided by total eligible kg)?
Normal runs count. The local rule either includes all changeovers or excludes all changeovers for both lines. If the evidence does not establish a unique winner, choose INSUFFICIENT.
One month. Each run has one reading with the same run ID. A reading's meter serves exactly one line on the run day. Assignment start is inclusive and end exclusive.
K7=assignment ID, M6=meter ID, L3=line, T2=start day, T8=end day.
J9=run ID, D1=day, S5=status (P=normal, Q=changeover), V7=output kg, V3=energy kWh.
K7,M6,L3,T2,T8
890,54,A,1,17
649,36,A,17,32
415,36,B,1,17
350,54,B,17,32
J9,D1,S5,V7
853,23,P,37
462,1,P,56
440,17,Q,75
139,23,P,11
289,2,P,37
590,28,Q,30
J9,M6,V3
590,36,29
440,54,43
462,36,86
139,54,74
853,36,62
289,54,76
Include all changeovers.
Return exactly one label from A, B, INSUFFICIENT. Do not include an explanation or any other text.
~~~

## R1 · Descriptive fields

~~~text
Which production line has the higher official energy intensity (total eligible kWh divided by total eligible kg)?
Normal runs count. The local rule either includes all changeovers or excludes all changeovers for both lines. If the evidence does not establish a unique winner, choose INSUFFICIENT.
One month. Each run has one reading with the same run ID. A reading's meter serves exactly one line on the run day. Assignment start is inclusive and end exclusive.
Assignments, runs and meter readings in CSV. Column names give meanings and units.
assignment_id,meter_id,line,start_day,end_day
890,54,A,1,17
649,36,A,17,32
415,36,B,1,17
350,54,B,17,32
run_id,day,status,output_kg
853,23,normal,37
462,1,normal,56
440,17,changeover,75
139,23,normal,11
289,2,normal,37
590,28,changeover,30
run_id,meter_id,energy_kWh
590,36,29
440,54,43
462,36,86
139,54,74
853,36,62
289,54,76
Include all changeovers.
Return exactly one label from A, B, INSUFFICIENT. Do not include an explanation or any other text.
~~~

## R2 · Typed semantic layer

~~~text
Which production line has the higher official energy intensity (total eligible kWh divided by total eligible kg)?
Normal runs count. The local rule either includes all changeovers or excludes all changeovers for both lines. If the evidence does not establish a unique winner, choose INSUFFICIENT.
One month. Each run has one reading with the same run ID. A reading's meter serves exactly one line on the run day. Assignment start is inclusive and end exclusive.
Metric: energy intensity [kWh/kg] by line. Measure: reading energy [kWh]. Denominator: run output [kg].
Relations: Reading.run_id = Run.run_id, Reading.meter_id = Assignment.meter_id where start_day <= Run.day < end_day. Run.status is the eligibility field.
Assignment(assignment_id,meter_id,line,start_day,end_day)
890,54,A,1,17
649,36,A,17,32
415,36,B,1,17
350,54,B,17,32
Run(run_id,day,status,output_kg)
853,23,normal,37
462,1,normal,56
440,17,changeover,75
139,23,normal,11
289,2,normal,37
590,28,changeover,30
Reading(run_id,meter_id,energy_kWh)
590,36,29
440,54,43
462,36,86
139,54,74
853,36,62
289,54,76
Include all changeovers.
Return exactly one label from A, B, INSUFFICIENT. Do not include an explanation or any other text.
~~~

## R3 · Textual graph

~~~text
Which production line has the higher official energy intensity (total eligible kWh divided by total eligible kg)?
Normal runs count. The local rule either includes all changeovers or excludes all changeovers for both lines. If the evidence does not establish a unique winner, choose INSUFFICIENT.
One month. Each run has one reading with the same run ID. A reading's meter serves exactly one line on the run day. Assignment start is inclusive and end exclusive.
Metric: energy intensity [kWh/kg] by line. Measure: reading energy [kWh]. Denominator: run output [kg].
Graph: each row starts with a typed node, then predicate=value edges. Reading links to Run by run_id and Assignment by meter_id where start_day <= Run.day < end_day. Run.status is the eligibility field.
Assignment:890 meter_id=54 line=A start_day=1 end_day=17
Assignment:649 meter_id=36 line=A start_day=17 end_day=32
Assignment:415 meter_id=36 line=B start_day=1 end_day=17
Assignment:350 meter_id=54 line=B start_day=17 end_day=32
Run:853 day=23 status=normal output_kg=37
Run:462 day=1 status=normal output_kg=56
Run:440 day=17 status=changeover output_kg=75
Run:139 day=23 status=normal output_kg=11
Run:289 day=2 status=normal output_kg=37
Run:590 day=28 status=changeover output_kg=30
Reading:590 meter_id=36 energy_kWh=29
Reading:440 meter_id=54 energy_kWh=43
Reading:462 meter_id=36 energy_kWh=86
Reading:139 meter_id=54 energy_kWh=74
Reading:853 meter_id=36 energy_kWh=62
Reading:289 meter_id=54 energy_kWh=76
Include all changeovers.
Return exactly one label from A, B, INSUFFICIENT. Do not include an explanation or any other text.
~~~
