def _examples(terms, first, second, third):
    for term in terms.split("|"):
        for pattern in (first, second, third):
            yield pattern.format(term)


def cases():
    yield from _examples(
        "AF point selection|continuous AF|single-shot AF|back-button AF|"
        "AF tracking sensitivity|MF assist|focus peaking in MF mode|MF magnification",
        "Where does the camera manual explain {}?",
        "The photography instructor demonstrated {} with a macro lens.",
        "I recorded a short viewfinder demo of {} for the workshop.",
    )
    yield from _examples(
        "a BS in applied mathematics|a BS in computer engineering|a BS in chemistry|"
        "a BS in geophysics|a joint BS/MS in statistics|a second BS in nursing|"
        "a BS with honors in physics|a dual BS degree in biology and psychology",
        "Which transfer credits count toward {}?",
        "The registrar sent me the graduation requirements for {}.",
        "My academic adviser helped me plan the last two semesters of {}.",
    )
    yield from _examples(
        "SMD fuse|SMD resistor array|SMD inductor|SMD status LED|"
        "SMD ceramic capacitor|SMD push button|SMD rectifier|SMD crystal oscillator",
        "Check the footprint of the {} against the PCB layout.",
        "The {} sits next to the power connector on the prototype board.",
        "Our assembly drawing lists a replacement part number for the {}.",
    )
    yield from _examples(
        "baseline age|body mass index|systolic blood pressure|fasting glucose|"
        "total cholesterol|resting heart rate|weekly exercise time|daily sodium intake",
        "The balance table reports the standardized mean difference (SMD) for {}.",
        "How did propensity score matching affect the SMD for {} in our cohort study?",
        "We plotted the absolute SMD for {} before and after weighting the cohorts.",
    )
    yield from _examples(
        "POS receipt printer|POS card reader|POS terminal|POS cash drawer|"
        "POS barcode scanner|POS customer display|POS touchscreen|POS keyboard",
        "The cashier connected the new {} at the checkout counter.",
        "Is the {} compatible with our store's existing register software?",
        "The retail support team needs the model number of the {}.",
    )
    yield from _examples(
        "auxiliary verbs|possessive pronouns|proper nouns|numerals|"
        "subordinating conjunctions|comparative adjectives|modal verbs|adverbs of degree",
        "Which POS tag does the corpus use for {}?",
        "Our linguistics lab measured POS tagging accuracy on {}.",
        "The annotation guide includes examples of POS labels for {} in context.",
    )
    yield from _examples(
        "promoter regions|distal enhancers|open chromatin|conserved noncoding regions|"
        "introns|candidate regulatory elements|repetitive DNA|intergenic regions",
        "The genome browser highlights predicted TF binding sites in {}.",
        "We compared transcription factor (TF) motif frequencies in {} across species.",
        "Do the ChIP-seq data show evidence of TF binding in {}?",
    )
    yield from _examples(
        "tf.data.Dataset|tf.keras.Model|tf.Tensor|tf.function|"
        "tf.Variable|tf.GradientTape|tf.constant|tf.keras.layers.Dense",
        "The TensorFlow notebook has a minimal example using {}.",
        "Our Python code imports TensorFlow as tf and uses {} in the training loop.",
        "Could you add a link to the TensorFlow API reference for {}?",
    )
    yield from _examples(
        "std::assume_aligned|std::is_class|std::bitset|std::getchar|"
        "std::filesystem::path|std::atomic_flag|std::is_assignable|std::basic_string",
        "Which C++ header declares {}?",
        "The compiler diagnostic points to a line that uses {}.",
        "Our C++ reference card includes a usage example for {}.",
    )
    yield from _examples(
        "ClassLoader|AssignmentQueue|AssetManager|PassThroughStream|"
        "AssertionError|DocumentParser|CumulativeSum|SubtitleTrack",
        "The IDE can find the class definition for {}.",
        "Can we move {} into a separate module without creating a circular import?",
        "The API docs show the constructor signature for {}.",
    )
    yield from _examples(
        "kill|pkill|bash|touch|less|wc|head|tail",
        "The Unix lab starts with a look at the manual page for `{}`.",
        "Run `type -a {}` to see how Bash resolves that command.",
        "Our shell tutorial explains the exit status of `{}`.",
    )
    yield from _examples(
        "brass stopcock|bypass valve|threaded pipe nipple|drain cock|"
        "screw plug|check valve assembly|close nipple|butt weld",
        "The piping diagram shows a {} near the pump inlet.",
        "We checked the {} for leaks during the pressure test.",
        "Can you mark the location of the {} on the plumbing schematic?",
    )
    yield from _examples(
        "peak jerk|RMS jerk|the jerk limit|jerk at the end of each move|"
        "ball screw backlash|lead screw pitch|the ball screw preload|lead screw runout",
        "The engineering team discussed {} while reviewing the linear stage design.",
        "How does {} affect positioning accuracy on this CNC mill?",
        "The linear stage test report gives a value for {} in SI units.",
    )
    yield from _examples(
        "acid-base titration|complexometric titration|a colorimetric assay|"
        "gravimetric analysis|mass spectrometry|potentiometric titration|"
        "a quantitative protein assay|atomic absorption analysis",
        "We prepared calibration standards for {} in the chemistry lab.",
        "The analytical chemistry course covers {} in the second semester.",
        "Which glassware should I set out for the lab session on {}?",
    )
    yield from _examples(
        "analytic continuation|homogeneous polynomials|associative algebras|"
        "cumulative distribution functions|classical mechanics|asymptotic analysis|"
        "homotopy groups|passive coordinate transformations",
        "The mathematics department has a set of lecture notes on {}.",
        "Which textbook would you recommend for a first course covering {}?",
        "We worked through an example from the chapter on {}.",
    )
    yield from _examples(
        "the anal canal|the brachial plexus|the breastbone|the carotid sinus|"
        "the seminal vesicles|the superficial fascia|the rectum|the renal pelvis",
        "The anatomy atlas includes a cross section showing {}.",
        "Our medical illustration team labeled {} on the anatomical model.",
        "Which diagram in the anatomy textbook shows {}?",
    )
    yield from _examples(
        "tufted titmouse|great tit|coal tit|Eurasian blue tit|"
        "American woodcock|red-cockaded woodpecker|brown booby|yellow-vented bulbul",
        "The ornithology lab archived a recording of a {} call.",
        "Can the bird survey app identify a {} from a photograph?",
        "The field guide includes a range map for the {}.",
    )
    yield from _examples(
        "dickite|arsenopyrite|cassiterite|cummingtonite|"
        "titanite|sphalerite|spessartine|analcime",
        "The mineralogy collection includes a specimen of {}.",
        "Which diffraction peaks helped identify {} in the powdered rock sample?",
        "The geology students examined {} under a polarizing microscope.",
    )
    yield from _examples(
        "cockpit lighting|the cockpit voice recorder|the cockpit door sensor|"
        "the standby compass|the pitot heat switch|the flap screw jack|"
        "the cockpit air supply|the rudder pedal assembly",
        "The aircraft maintenance manual includes a test procedure for {}.",
        "Our flight simulator has a fault scenario involving {}.",
        "The flight crew logged a maintenance request concerning {}.",
    )
    yield from _examples(
        "dam crest elevation|spillway discharge|reservoir drawdown|flow through the bypass channel|"
        "seepage beneath the dam|the mass of trapped sediment|dam foundation settlement|canal depth",
        "How did the hydraulic engineers measure {}?",
        "The annual reservoir report includes a graph of {} over time.",
        "The civil engineering team compared predicted and observed values for {}.",
    )
    yield from (
        "AF stands for audio frequency on this radio schematic.",
        "Turn the AF gain knob on the receiver to adjust the speaker volume.",
        "The ECG archive uses AF as the label for atrial fibrillation.",
        "The cardiology registry records the date of the first documented AF episode.",
        "Select AF-S for single autofocus in the camera menu.",
        "The lens barrel has a physical AF/MF switch next to the zoom ring.",
        "The phase detector feeds the camera's AF processor.",
        "My diploma lists the degree as B.S. in Electrical Engineering.",
        "Our university offers both BA and BS tracks in economics.",
        "The ASCII chart labels the backspace control character BS.",
        "How does the terminal emulator handle a BS followed by a space?",
        "The wireless network model assigns each user to a base station (BS).",
        "The antenna diagram shows the BS at the center of the radio cell.",
        "The drawing cites BS EN ISO 9001 in the quality management notes.",
        "The motherboard uses a mix of through-hole and SMD parts.",
        "Is the SMD package small enough to fit between the two PCB traces?",
        "The bill of materials lists the SMD and through-hole versions separately.",
        "Our meta-analysis reports a pooled SMD with a confidence interval.",
        "The legend defines SMD as standardized mean difference.",
        "The restaurant POS system prints a separate ticket for the kitchen.",
        "Can the POS software reconcile cash sales at the end of a shift?",
        "The POS tagger classified the word 'run' as a noun in this sentence.",
        "The treebank stores the lemma and POS in adjacent columns.",
        "We rewrote the Boolean expression in product-of-sums (POS) form.",
        "The logic design exercise asks for both SOP and POS expressions.",
        "The radio spectrum chart places MF between LF and HF.",
        "The maritime radio has a separate antenna for the MF band.",
        "Our receiver logs medium-frequency signals under the label MF.",
        "The water treatment diagram labels the microfiltration unit MF.",
        "The recommender system uses matrix factorization (MF) to estimate ratings.",
        "The matrix factorization benchmark compares MF with a popularity baseline.",
        "In our search index, TF counts occurrences of a term in a document.",
        "The information retrieval assignment compares raw TF with log-scaled TF.",
        "The search engine tutorial includes a worked TF-IDF example.",
        "The control systems textbook abbreviates transfer function as TF.",
        "The cell biology glossary expands TF to transcription factor.",
        "Our machine learning team uses TF as shorthand for TensorFlow.",
        "The exported TF model has a single input tensor.",
        "The file system lecture covers the Berkeley Fast File System (FFS).",
        "The BSD disk image contains an FFS partition.",
        "The insurance dataset separates fee-for-service (FFS) claims by year.",
        "The health economics seminar compares FFS reimbursement with capitation.",
        "The nursing glossary expands SOB to shortness of breath.",
        "The psychology department offers a seminar on cognitive behavioral therapy (CBT).",
        "The CBT workbook is on the reading list for our clinical psychology course.",
        "The optics bench has a microscope with differential interference contrast (DIC).",
        "The DIC microscopy images show the edges of the transparent fibers.",
        "The anatomy lecturer used the abbreviation GI for gastrointestinal.",
        "The campus map marks each wireless access point with the letters WAP.",
        "Our networking class compared the WAP gateway with a standard HTTP proxy.",
        "The network monitoring dashboard displays the BFD session state for each router.",
        "The digital archive has a collection of programs written for the BBC Micro.",
        "The Unicode test suite includes a WTF-8 sample with an unpaired surrogate.",
        "The engineering calculator labels the least significant digit as LSD.",
        "The statistics textbook gives a worked example of Fisher's LSD test.",
        "The video editor can import subtitles in Advanced SubStation Alpha (ASS) format.",
        "Can the subtitle converter preserve the styles in captions.ass?",
        "The ASS subtitle track uses a separate style for speaker names.",
        "The media player displays the embedded .ass subtitles correctly.",
        "The renderer reads font names from the ASS style section.",
        "The compiler emitted three assembly instructions for that loop.",
        "The disassembler labels the entry point of each function.",
        "The assembler accepts both uppercase and lowercase register names.",
        "The x86 accumulator register holds the intermediate result.",
        "We compared cumulative CPU time with elapsed wall time.",
        "The documentation generator skips private class members.",
        "The classpath contains two versions of the same Java library.",
        "The Java class file begins with a fixed magic number.",
        "The TypeScript compiler checks definite assignment in the constructor.",
        "The Python test uses assertEqual to compare the two lists.",
        "Our unit test failed at the assertion on the last line.",
        "The parser treats a pass statement as an empty operation in Python.",
        "The CSS class name is stored in the className property.",
        "The browser applies the stylesheet to every matching button element.",
        "The submit button has no accessible name in the browser's accessibility tree.",
        "The database stores each association in a separate join table.",
        "The SQL query uses the alias total_mass for the aggregate column.",
        "The asset pipeline compresses each image before packaging the app.",
        "The graphics engine uses a depth pass before the lighting pass.",
        "Set the high-pass filter cutoff in the audio processing panel.",
        "The cache hit rate increased after we added a local index.",
        "The garbage collector reclaimed the unused objects.",
        "The operating system reassigns orphan processes to a new parent.",
        "The debugger shows a zombie process waiting for its parent to collect the exit status.",
        "The print daemon starts when the workstation boots.",
        "The test runner sends SIGTERM to the child process at the timeout.",
        "The process monitor has a button labeled Kill Process.",
        "The Unix kill command takes a process ID as an argument.",
        "The scheduler can abort a batch job if its time limit expires.",
        "The profiler recorded a spike in page faults during startup.",
        "The deadlock occurred when two threads acquired locks in opposite orders.",
        "The compiler skipped the dead code after the return statement.",
        "We used a dummy variable to encode the categorical predictor.",
        "The spreadsheet contains a column for the cumulative sum of all payments.",
        "The WebAssembly module exports a function named add.",
        "The Sass compiler generated a CSS file for each theme.",
        "The web scraper extracted citation titles from the archive.",
        "The database lecture covers Cassandra's partition key.",
        "The editor highlights unmatched parentheses in the expression parser.",
        "The map rendering library draws the compass rose in the lower left corner.",
        "The glossary defines jerk as the time derivative of acceleration.",
        "A jerk-limited trajectory keeps the motion of the robotic arm smooth.",
        "The pipe catalog lists the thread size for each reducing nipple.",
        "The grease nipple on the bearing housing is visible in the cutaway view.",
        "The carpentry class practiced making a butt joint with two boards.",
        "The inspector measured the width of the butt seam between the panels.",
        "The bridge drawing shows a buttress at each end of the arch.",
        "A butterfly valve controls the flow through the cooling loop.",
        "The maintenance log records wear on the ball screw and nut.",
        "The parts list specifies a slotted screw with a brass head.",
        "The diesel engine test stand measures the torque of the retarder.",
        "The materials lab compared two flame-retardant fabrics.",
        "The spectrometer uses a retarding potential to select electrons by energy.",
        "The seepage model accounts for cracks in the concrete dam.",
        "A backhoe cleared sediment from the irrigation canal.",
        "The aircraft engineer measured the cockpit noise level during taxi.",
        "The chemist recorded the final burette reading after the titration.",
        "The assay plate has a separate row for calibration standards.",
        "The metallography lab compared the grain sizes of two titanium alloys.",
        "The report gives the mass fraction of copper in the brass sample.",
        "The lecture on gas laws included a graph illustrating Gay-Lussac's law.",
        "The geology map shows a basalt dyke cutting across the sedimentary layers.",
        "The electric field simulation uses a homogeneous dielectric.",
        "The circuit diagram shows a Dickson charge pump with three stages.",
        "The econometrics notebook runs an augmented Dickey-Fuller test on the series.",
        "We used Wang tiles to generate a nonrepeating texture for the model.",
        "The astronomy catalog gives the coordinates in sexagesimal notation.",
        "The nautical science class measured the altitude of the Sun with a sextant.",
        "The genetics diagram labels the sex chromosomes separately from the autosomes.",
        "The pedigree chart distinguishes homozygous and heterozygous genotypes.",
        "The anatomy slide labels the external anal sphincter.",
        "The radiology department cataloged the breast ultrasound images by exam date.",
        "The dental model shows the root canal in cross section.",
        "The botanical survey counted root suckers around each aspen tree.",
        "The horticulture manual describes the leaf shape of the pussy willow.",
        "The ecology team measured the dry biomass of the seagrass samples.",
        "The entomology exhibit includes a model of a cockroach antenna.",
        "The wildlife camera captured a raccoon crossing the stream.",
        "The marine biology lab measured the shell length of each cockle.",
        "The bird census recorded a flock of black cockatoos near the forest edge.",
    )
