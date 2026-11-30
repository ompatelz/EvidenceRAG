# Candidate natural-PDF evaluation

These two publisher PDFs are proposed as new document families. No EvidenceRAG
inference has been run on these families for this evaluation. The labels below
are provisional source checks for owner review.

| Family | Candidate source | Question | Proposed judgment |
| --- | --- | --- | --- |
| NWS cloud classifications | [Cloud Classifications and Characteristics](https://www.weather.gov/media/lmk/soo/cloudchart.pdf) | What altitude range does the guide give for mid-level cloud bases? | 6,500–20,000 feet. Check the Mid-level clouds section. |
| NWS cloud classifications | Same PDF | Which cloud type can follow cumulus congestus if instability, moisture, and lift are sufficient? | Cumulonimbus. Check the Low-level clouds section and retain all three conditions. |
| NWS cloud classifications | Same PDF | What minimum radar reflectivity in dBZ does the guide prescribe for identifying a shelf cloud? | The guide describes location and appearance. A numeric radar threshold is absent from the shelf-cloud description. Confirm absence throughout the PDF. |
| USGS groundwater flow and quality | [USGS Circular 1357](https://pubs.usgs.gov/circ/1357/pdf/circ1357.pdf) | From what event is groundwater age measured in this circular? | From recharge reaching the water table and becoming isolated from the atmosphere. Check printed page 31. |
| USGS groundwater flow and quality | Same PDF | Why does the report qualify groundwater age as apparent? | Many variables affect estimate accuracy. Check printed page 31. |
| USGS groundwater flow and quality | Same PDF | What equipment model number does the groundwater-age sidebar specify for measuring the tritium it discusses? | The sidebar describes tracers without specifying an equipment model. Check printed page 31. |

For owner review, confirm each question, acceptable answer, source anchor,
ambiguity, and any visual dependency. Confirm source-use terms before committing
a manifest, particularly for photographs and other third-party assets. Candidate
questions use the publishers' text only. Record exact PDF hashes and canonical
page and evidence IDs from the parser. Assign all versions of each family to the
same split.

Use the [declaration procedure](../docs/evaluation_protocol.md#declaring-a-fresh-final-test)
to lock the reviewed inputs, retrieval, prompt, model, metrics and run conditions
before inference. Report correct answers over answerable questions and false
answers over unanswerable questions. Review final claims against citing regions.
Classify direct citation support separately from joint multi-page support.
Retain per-question outputs and distinguish the fresh natural-document results
from the synthetic drafting diagnostic.
