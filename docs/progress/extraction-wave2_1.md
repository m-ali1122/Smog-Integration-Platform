# extraction-wave2_1 progress
STATUS: DONE (12/12 papers)
DONE: W4226066804, W4220834920, W7128295864, W2741465559, W7168160311, W1984767934, W3047700177, W4386390424, W2521686738, W4225143053, W2802655500, W2093962683
NEXT: none
ISSUES: (1) manuscript line-number margins (standalone numbers between lines; W2741465559, W7168160311, W2521686738) break verbatim matching; builders/wave2_1/mk.py has fixq() that returns the real page span (line numbers kept inside the quote). (2) W2521686738 and W2802655500: corpus text is the Supplementary Information only, so claims=[] with a note (the latter off_topic). Builders in extraction/builders/wave2_1/.
