## 01. New ideas and feedback (append here)

Add new ideas at the bottom. Keep them here until evaluated; do not automatically expand the active milestone. Once approved, assign a milestone and update the decision log, requirements and acceptance criteria.

| Idea ID | Date | Idea / user need | Benefit | Proposed milestone | Status / decision |
|---|---|---|---|---|---|
| I-001 | 2026-12-08 | Monthly demand/PV totals and reference facility templates | Better preliminary patterns | V0.5–0.6+ | Backlog |
| I-002 | 2026-12-08 | PV/BESS/PCS sizing scenario comparison | Rapid design alternatives | V0.7 | Proposed |
| I-003 | 2026-12-08 | Multiple CHP units, fuel and heat recovery, CO2 | More complete CHP assessment | After core scope / finance | Backlog |
| I-004 | 2026-12-08 | Export limits, grid charging, peak shaving, market dispatch | Alternative operational controls | Future | Backlog; new dispatch model |
| I-005 | 2026-12-08 | Offline regional NEDO and project-derived demand profiles | Weather-informed and facility-informed quick estimate | V0.3b | Proposed; data permissions and validation pending |
| I-006 | 2026-12-08 | Guided presets, independent selectors, unavailable-method guidance | Clear workflow and mixed input support | V0.3a onward | Proposed |
| I-007 | 2026-12-08 | Export existing Excel report format with graphs | Preserve legacy reporting workflow | V0.7a | Proposed; fidelity test required |




2026-12-10
1. Add school in category and think about appropriate profile to be used in v0.3b Demand provile. Daytime, COnstant, Based on type of facility selected (predefine profile for this type of facilitiy), then referance with existing data of types of facility. Implement this as well with sample data of demand of facilities, later the base data will be replaced with actual example data.

1. Error messages in Japanese and English, implemented in most parts, check and add if necessary
2. Add region selection menu side to the location so that the user donot have to expand optional input entry section. SInce we are implementing it in v3.0b it should be taken out.
3. Currently the input headings colors are changed, need to change color of sub heading as well. Make heading dark and sub heading faint of same color. For example Demand Orange, Available data, Available demand, Demand Profile in faint yellow color. Repete similar for all
4. Simulation section result page:
Currently if any setting is changed the quick adjustment section collapses and shows the message that the rsult shown are of previous simulation, rahter than forcing to recalculate, can we automatically change the values, 
Or if recalculate section is necessary let us place them in top and bottom so that the user knows where to click 
Or is it possiblle to  place Quick adjustment menu in side bar same as earlier version V1, but improvised with current bar type view of battery so that user can check their result by changing battery values
or is it better to split main section and provide section to adjust values and see result.
The ultimate objective is the user should be able to view the changes made by change values in the graph and clauclaiton result side by side rather than scrolling frequently. 
5. Add additional graph section below current detailed operation graph where the user can see continious profile of the simulation so that they can check the result of desired timeline by sliding the graph and zooming in and out to change the range of graph displayed in the graph. Or add option to select 60 Days, 100 days, 365 days like option tions in current graphs is also ok.Since this graph can be zoomed in/out dragged i think we can change the menu in existing graph to select bumber of days. Please thiks and give possible solution also please check do this type of graph has play button. 
6. Is it possoble to create a Pdf report in current legacy template showing values and graphics in landscape A4 size? The current graphs can be used. Is it possible to release in v0.3?
7. Can we allow the user to upload normalized nisyaryo and demand in this version
4. Since we have implemented NEDO data processing module can we allow user to upload two raw data downloaded from METPV20 and use developed tool in this this version? 
5. We will later think to  Directly link NEDO and Link JPEX

Create and manage folders and files so that it will be easier to manage in the duture. I want to create a clear distinction between folders that needs to be shared with the user and that should not be shared with user like the personal note, development road map etc. I want to arrange files and folder such that it can be easily filtered while sharing to the users. 



