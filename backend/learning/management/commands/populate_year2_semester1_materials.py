import html

from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from learning.models import LearningResource, Quiz, QuizQuestion, Unit


COURSES = {
    "BIS 2201": {
        "title": "Information Processing and Organisation I",
        "source_notes": [
            "2 Examining",
            "3 cataloguing codes",
            "Catalogue",
            "descriptive cataloguing",
            "physical form catalogue",
            "library classification",
            "9 classification",
            "subject cataloguing",
        ],
        "outcomes": [
            "Explain how bibliographic control supports discovery and access.",
            "Create consistent descriptive metadata for common information objects.",
            "Apply classification, subject access and authority control to a collection.",
        ],
        "slides": [
            ("The information organisation workflow", "Information organisation turns an item into a findable, distinguishable and retrievable record. The workflow moves from examining the item, identifying its resource type, recording descriptive details, selecting access points, assigning subjects or class numbers, and checking the finished record.", "For a textbook, record the preferred title, statement of responsibility, edition, publication details, physical description, identifiers and controlled subject terms."),
            ("Description and access points", "Descriptive metadata represents an item and distinguishes it from similar items. Access points include names, titles and subjects. Use a documented cataloguing standard and local policy so different cataloguers make compatible decisions.", "Two books with the same title can be distinguished by author, edition, publisher and year. A name authority record helps collocate works by the same person."),
            ("Classification and subject analysis", "Classification places resources in a structured subject arrangement; subject headings describe what a work is about in terms users can search. Analyse the work's central topic, audience, scope and form before assigning terms.", "A work about preserving digital archives may need a preservation subject term and a class number reflecting archival or digital preservation policy."),
            ("Cataloguing codes and consistent entries", "A cataloguing code is a formal set of rules and terminology that guides description, headings and references. Codes promote consistency between cataloguers and libraries. A useful code should be clear, practical, sufficiently comprehensive and adaptable to different resources.", "When two cataloguers describe the same edition, a shared code helps them record the same core elements and establish compatible access points."),
            ("Catalogue forms and subject access", "Catalogues have appeared as printed books, cards, sheaf files, microforms and online catalogues. Subject cataloguing analyses what a resource is about and provides controlled subject headings; descriptive cataloguing identifies the resource itself. Online catalogues support flexible searching and updates.", "A user who remembers only a topic can search subject headings, while a user who knows an author can use a name access point."),
        ],
        "practice": [
            ("Examine an information material", "For a book with a title page, verso, preface, contents page and index, explain the order in which you would examine these parts and what evidence each contributes to a catalogue record."),
            ("Compare cataloguing code principles", "Define a cataloguing code, describe four qualities of a good code, and explain how shared rules improve consistency and retrieval across libraries."),
            ("Separate description from subject access", "A textbook on library classification has an author, edition and publication data. List descriptive elements for identifying it, then propose subject concepts a user might search."),
            ("Compare catalogue forms", "Compare a card catalogue, printed catalogue and online public access catalogue (OPAC) for updating, searching, space, cost and user access."),
            ("Apply classification", "Explain how you would identify the main subject of a work, select a suitable class in an authorised scheme, and use notation to place it near related works."),
            ("Resolve conflicting title evidence", "A book cover and title page show slightly different titles, and the publisher's website gives a different publication year. Explain which sources you would examine, how you would record the evidence, and what you would do with variant information."),
            ("Create an authority access point", "A creator publishes under a full name, initials and a pseudonym. Describe how you would choose and record an authorised access point and guide users from the variant forms."),
            ("Choose a specific subject approach", "A work covers both general library services and a detailed topic within classification. Explain how you would analyse its main subject and decide whether a broad or more specific class and subject terms are appropriate."),
            ("Review a catalogue record", "Prepare a short quality-check list for a new catalogue record. Include checks for title and responsibility, edition, publication details, access points, subject terms and classification."),
            ("Support different search approaches", "A student knows the author's name but not the title, while another student knows only the topic. Explain which catalogue access points or search steps could help each student find the same resource."),
        ],
        "quiz": [
            ("What is the main purpose of a library catalogue?", ["To identify and locate a library's resources", "To list only books for sale", "To replace all classification schemes", "To record staff attendance"], 0, "A catalogue is an organised inventory and access tool for a library's collection."),
            ("A catalogue representing holdings from multiple libraries is commonly called a:", ["Union catalogue", "Accession register", "Shelf list", "Book index"], 0, "A union catalogue combines or represents holdings from more than one library."),
            ("Which is a descriptive cataloguing task?", ["Recording title, creator, edition and publication details", "Assigning a topic heading only", "Arranging a disaster response", "Selecting a network topology"], 0, "Descriptive cataloguing records details that identify and distinguish an item."),
            ("Subject cataloguing primarily provides access by:", ["The intellectual subject matter of a resource", "The item's physical height only", "The date a borrower joined", "The library's opening hours"], 0, "Subject cataloguing analyses what a work is about and assigns subject access."),
            ("Why examine the title page and its verso?", ["They can provide authoritative title, responsibility and publication evidence", "They show the library's network password", "They replace the contents page", "They identify a book's borrowers"], 0, "The preferred sources in an item help produce accurate descriptive data."),
            ("A classification scheme is used mainly to:", ["Arrange resources by subject and express their position with notation", "Create author biographies", "Record borrowing fines", "Set an item's copyright term"], 0, "Classification organises knowledge and supports shelving and browsing."),
            ("Which is a practical advantage of an online catalogue over a printed catalogue?", ["Records can be updated and searched in multiple ways", "It never needs maintenance", "It cannot contain bibliographic data", "It works without any access device"], 0, "An online catalogue can support flexible retrieval and more timely record updates."),
            ("A good cataloguing code helps libraries achieve:", ["Consistent, understandable catalogue entries", "Identical collections in every library", "Automatic subject analysis without people", "Permanent prevention of all catalogue errors"], 0, "Shared rules make description and access points more consistent."),
        ],
        "references": [
            ("RDA Steering Committee. RDA: Resource Description and Access.", "Use the official RDA Toolkit to consult current instructions for describing resources and recording relationships.", "https://www.rdatoolkit.org/"),
            ("OCLC. Dewey Decimal Classification.", "Consult the official DDC overview and authorised access pathways when learning classification practice.", "https://www.oclc.org/en/dewey.html"),
            ("Library of Congress. Library of Congress Authorities.", "A practical authority-file reference for names, subjects and variant forms.", "https://authorities.loc.gov/"),
            ("IFLA. Library Reference Model (LRM).", "A conceptual model for understanding entities and relationships in bibliographic information.", "https://www.ifla.org/g/bibliography/ifla-library-reference-model/"),
        ],
    },
    "BIS 2202": {
        "title": "Information Searching and Retrieval",
        "source_notes": ["informaton retrieval notes"],
        "outcomes": [
            "Translate an information need into searchable concepts and questions.",
            "Construct and refine queries using keywords, Boolean logic and field limits.",
            "Evaluate search results for relevance, authority, coverage and bias.",
        ],
        "slides": [
            ("From information need to search plan", "Clarify the user's purpose, audience, time range, location and preferred source types. Break the topic into core concepts, list synonyms and related terms, then choose databases whose coverage matches the question.", "For research on mobile access to health information among rural students, concepts include mobile access, health information and rural students; synonyms broaden each concept."),
            ("Query construction", "Boolean AND narrows by requiring concepts together; OR broadens with synonyms; NOT excludes only when the excluded concept is unambiguously irrelevant. Phrase searching, truncation and field limits depend on each database's syntax.", "Use (teenager OR adolescent) AND (digital literacy OR online skills), then test whether the database supports quotation marks or truncation."),
            ("Search tools and source selection", "Use catalogues for books and holdings, scholarly databases for indexed research, repositories for open scholarship and web search for broader discovery. Check coverage dates, subject scope, language and document types before relying on a tool.", "A single general web search is not a substitute for a subject database when a systematic evidence search is required."),
            ("Screening and relevance", "Screen titles and abstracts against explicit inclusion criteria. Distinguish topical relevance from authority and quality. Keep a search log with database, date, exact query, filters and screening decisions so the process can be repeated.", "A recent blog may be relevant to a topic but may not provide peer-reviewed evidence or transparent methods."),
            ("Evaluation and iterative searching", "Inspect authorship, evidence, publication process, date, purpose, citations and conflicts of interest. Refine searches when results are too broad or narrow, and use citation chaining to identify related work.", "If results omit a local population, add locally used terminology and search a regional repository or institutional catalogue."),
        ],
        "practice": [
            ("Build a concept table", "For the question 'How do university students use open educational resources?', identify three concepts, two synonyms for each and one phrase that might be searched exactly."),
            ("Write two queries", "Write one broad and one precise Boolean query for research on digital preservation training in public archives. Explain the effect of each operator."),
            ("Choose sources", "Select two suitable search tools for a question about local newspaper history and justify what each tool contributes."),
            ("Evaluate a result", "A result has an anonymous author, no publication date and several claims without citations. List checks you would make before citing it and explain when you would exclude it."),
            ("Keep a reproducible log", "Design a search-log row for a database search. Include the fields needed for another student to reproduce the search and understand your inclusion decisions."),
            ("Refine a broad search", "A search for digital preservation returns thousands of results. Identify two precise changes to the query or filters that could improve relevance, and explain what useful results each change might exclude."),
            ("Compare keywords and subject terms", "Search two databases for the same topic and find that one uses different subject vocabulary. Explain how you would combine keywords, synonyms and controlled subject terms."),
            ("Set screening criteria", "For a review of information-literacy training in universities, write three inclusion criteria and two exclusion criteria. Explain how consistent criteria make screening more reliable."),
            ("Handle duplicate records", "A search across several databases returns duplicate citations and records with incomplete details. Describe how you would identify duplicates, preserve useful metadata and record your decisions."),
            ("Adapt a search across databases", "A phrase-search operator works in one database but not another. Explain how you would check each tool's help, translate the search syntax and document the final queries."),
        ],
        "quiz": [
            ("Which operator usually narrows a search to records containing both concepts?", ["AND", "OR", "NOT", "NEAR"], 0, "AND requires both concepts in a matching record, so it usually narrows results."),
            ("When is OR especially useful?", ["Combining synonyms for the same concept", "Combining unrelated concepts to narrow", "Removing a publication date", "Ranking authors alphabetically"], 0, "OR broadens retrieval by accepting either synonym."),
            ("A search log primarily supports:", ["Transparency and reproducibility", "Automatic peer review", "Copyright transfer", "Network encryption"], 0, "A log records the query and decisions so the search can be repeated and assessed."),
            ("What is a good first step when a topic is too broad?", ["Add a concept or field limit that reflects the question", "Add unrelated synonyms", "Use NOT on a vague term", "Stop screening"], 0, "Carefully selected concepts and fields can improve precision."),
            ("What does relevance mean in searching?", ["How well a result addresses the user's information need", "Whether the result is the newest file", "Whether the item is free", "Whether the item has a long title"], 0, "Relevance is judged against the specific information need and context."),
            ("Citation chaining means:", ["Following references or citing works to discover related literature", "Deleting duplicates without review", "Changing a database password", "Searching only one title"], 0, "Backward and forward citation searching can reveal connected research."),
            ("Which source is usually best for finding a library's local holdings?", ["The library catalogue", "A random social-media post", "A weather site", "A generic image search"], 0, "A catalogue describes the collection and its access or availability."),
            ("Why record the search date?", ["Search databases and results change over time", "It proves every source is correct", "It replaces the search terms", "It removes selection bias"], 0, "Date and database details help interpret and reproduce changing searches."),
        ],
        "references": [
            ("Manning, C. D., Raghavan, P., and Schutze, H. Introduction to Information Retrieval. Cambridge University Press, 2008.", "A widely used open textbook covering indexing, retrieval models, evaluation and search systems.", "https://nlp.stanford.edu/IR-book/"),
            ("International Organization for Standardization. ISO 25964-1:2011, Thesauri and interoperability with other vocabularies.", "Use this standard as a reference for thesaurus structure and vocabulary interoperability.", "https://www.iso.org/standard/53657.html"),
            ("Cochrane. Searching for and selecting studies.", "A practical reference for transparent, systematic searching and documenting selection decisions.", "https://training.cochrane.org/handbook/current/chapter-04"),
            ("Google Scholar. Search help.", "A quick reference for search syntax and citation discovery; use subject databases for discipline-specific coverage.", "https://scholar.google.com/intl/en/scholar/help.html"),
        ],
    },
    "BIS 2203": {
        "title": "Computer Communication Network Fundamentals",
        "source_notes": ["Computer networks"],
        "outcomes": [
            "Describe how layered network models support communication between devices.",
            "Explain addressing, routing, switching and common transport protocols.",
            "Identify basic network risks and recommend responsible safeguards.",
        ],
        "slides": [
            ("Networks and layered communication", "A network connects devices so they can exchange data and share services. Layering separates responsibilities: applications create useful messages, transport manages end-to-end delivery, internet protocols address and route packets, and link technologies carry frames on a local medium.", "When a browser requests a web page, application data is carried by transport and internet layers before local network hardware sends frames."),
            ("Addresses, packets and routing", "An IP address identifies a network interface for packet delivery. Routers forward packets between networks using routing information; switches forward frames within a local network. Addressing and subnet design affect reachability and administration.", "A campus router can forward traffic from a library VLAN to an internet gateway while a switch connects devices within that VLAN."),
            ("Transport and application protocols", "TCP provides a reliable, ordered byte stream; UDP provides datagrams without TCP's built-in delivery guarantees. Applications select protocols according to their needs. DNS maps names to records, while HTTP-family protocols support web communication.", "File transfer requiring completeness may use a reliable transport, while some real-time traffic prioritises timeliness and tolerates loss."),
            ("Local networks and wireless access", "Ethernet and Wi-Fi provide common local network access. Access points connect wireless clients; switches interconnect local wired devices. Segmentation, capacity planning and secure configuration help maintain performance and separate services.", "Guest Wi-Fi should be separated from staff systems and protected with an approved authentication and access policy."),
            ("Security and troubleshooting", "Use authorised access, updates, strong authentication, encryption and least privilege. Troubleshoot from physical connection to local configuration, addressing, gateway, name resolution and application service. Record symptoms and changes without exposing credentials.", "If a website name fails but its approved address is reachable, check name resolution before changing unrelated device settings."),
        ],
        "practice": [
            ("Trace a web request", "Draw the main steps taken when a student opens a library catalogue, from browser name lookup to the server response. Label where DNS, transport, IP routing and local Wi-Fi participate."),
            ("Compare TCP and UDP", "Compare TCP and UDP for a large file download and a live voice call. State the trade-offs without claiming either protocol is always superior."),
            ("Plan a small network", "Sketch a simple two-floor library network with staff, public computers, wireless access and a server. Identify routers, switches, access points and one segmentation boundary."),
            ("Diagnose a connection issue", "A laptop connects to Wi-Fi but cannot open a named website; other devices work. Give a safe, ordered set of checks and explain what each result would indicate."),
            ("Recommend safeguards", "Propose five practical safeguards for a learning-centre network and map each safeguard to a risk it reduces."),
            ("Connect two library sites", "Draw a high-level network connecting a main library and a smaller branch. Show local devices, switches, routers and the link between sites, then explain where addressing and routing are needed."),
            ("Choose a connection medium", "Recommend wired or wireless connections for staff workstations, public laptops and a mobile study area. Compare coverage, reliability, mobility and management needs."),
            ("Explain a name-resolution problem", "A user can reach an approved service by its network address but not by its familiar name. Explain which network service may be involved and outline safe checks before changing settings."),
            ("Separate network services", "Propose how staff devices, public computers and guest wireless access should be separated. Explain what access should be allowed between groups and why."),
            ("Document a troubleshooting case", "Design a brief network incident record for a recurring connection failure. Include symptoms, affected users, time, checks performed, changes made and the outcome, without recording passwords."),
        ],
        "quiz": [
            ("Which device commonly forwards IP packets between networks?", ["Router", "Keyboard", "Printer", "Unmanaged file"], 0, "Routers forward packets across network boundaries using routing information."),
            ("What is a key property of TCP?", ["Reliable, ordered byte-stream delivery", "No connection state in every application", "Name-to-address translation", "Wireless encryption by itself"], 0, "TCP provides reliable and ordered delivery to applications."),
            ("What does DNS primarily help a client do?", ["Resolve domain names to records such as IP addresses", "Encrypt every file", "Assign book subject headings", "Replace a router"], 0, "DNS provides a distributed naming system used to look up records."),
            ("A switch most commonly forwards:", ["Frames within a local network", "Books between shelves", "Passwords to users", "Only email attachments"], 0, "Switching commonly forwards Ethernet frames within a LAN."),
            ("Why separate guest Wi-Fi from staff systems?", ["To limit unnecessary access between groups", "To make all passwords public", "To remove the need for updates", "To increase screen brightness"], 0, "Network segmentation limits exposure and supports access control."),
            ("Which is a sensible first troubleshooting check?", ["Confirm power, link and the affected device's network connection", "Disable all security controls", "Publish the Wi-Fi password", "Replace every device"], 0, "Start with simple, safe checks and progress systematically."),
            ("UDP is best described as:", ["A datagram transport without TCP's built-in reliable ordering", "A routing protocol that replaces IP", "A file format", "A wired connector"], 0, "UDP provides datagrams with fewer delivery guarantees than TCP."),
            ("Why document a network change?", ["To support accountability, recovery and future troubleshooting", "To expose credentials", "To avoid testing", "To make routing random"], 0, "Change records help assess impact and safely recover or troubleshoot."),
        ],
        "references": [
            ("Kurose, J. F., and Ross, K. W. Computer Networking: A Top-Down Approach. 8th ed., Pearson, 2021.", "A textbook introduction to application, transport, network, link and wireless networking.", "https://www.pearson.com/en-us/subject-catalog/p/computer-networking-a-top-down-approach/P200000003295"),
            ("Internet Engineering Task Force. RFC 9293: Transmission Control Protocol (TCP), 2022.", "The current TCP specification; consult it for authoritative protocol details.", "https://www.rfc-editor.org/rfc/rfc9293.html"),
            ("Internet Engineering Task Force. RFC 8200: Internet Protocol, Version 6 (IPv6) Specification, 2017.", "The core IPv6 specification.", "https://www.rfc-editor.org/rfc/rfc8200.html"),
            ("Internet Engineering Task Force. RFC 1034: Domain Names - Concepts and Facilities, 1987.", "Foundational reference for the DNS concepts and domain-name system.", "https://www.rfc-editor.org/rfc/rfc1034.html"),
        ],
    },
    "BIS 2204": {
        "title": "Publishing and Book Trade",
        "source_notes": ["BOOK TRADE", "publishing and booktrade"],
        "outcomes": [
            "Map the main stages and participants in a publishing workflow.",
            "Explain how identifiers, metadata, rights and formats affect distribution.",
            "Compare print, digital and open-access publishing choices.",
        ],
        "slides": [
            ("The publishing value chain", "Publishing transforms a manuscript or other work into a discoverable product. Typical stages include commissioning, editorial development, design, production, metadata creation, marketing, distribution, sales reporting and later rights or format management.", "A scholarly monograph may involve an author, editor, designer, printer or digital platform, wholesaler, bookseller and library."),
            ("Characteristics of the book trade", "A title is a prototype: its sales cannot be known with certainty before release. Publishing is high-risk, depends on expert selection, faces many competing titles, and combines high first-copy costs with low per-copy reproduction costs. Backlist titles and rights can help spread risk over time.", "An editor may compare a proposed book with similar titles, but reader response to the new title remains uncertain."),
            ("Editorial and production workflow", "Editorial assessment checks audience, scope, accuracy and fit. Copy-editing improves clarity and consistency; design and production create a usable, accessible format. Proofing checks the final output before release.", "A production schedule should include author review, permissions clearance, accessible document checks and final proof approval."),
            ("Identifiers and metadata", "An ISBN identifies a specific eligible book publication and format; it does not itself prove ownership or copyright. Accurate metadata supports ordering, discovery and sales workflows. Different formats or editions may need separate identifiers under applicable ISBN rules.", "A print paperback and an EPUB edition have distinct product records, even when they share the same work and title."),
            ("Rights, contracts and access models", "Publishing agreements define rights granted, territory, term, formats, remuneration and responsibilities. Copyright, licensing and permissions should be checked before including third-party content. Open access changes access terms but does not remove the need to manage rights.", "Before reusing an image, record its source, licence, required credit and any restrictions in the production file."),
            ("Book trade and digital distribution", "Publishers, wholesalers, retailers, libraries and direct platforms connect works to readers. Digital publishing introduces format validation, accessibility, platform metadata, digital-rights choices and preservation questions.", "A distribution plan should identify target readers, retail or library channels, format requirements, pricing and how corrections will be delivered."),
        ],
        "practice": [
            ("Map a publication", "Create a workflow for turning a locally authored information-literacy guide into a print and EPUB release. Assign responsibilities and identify two approval checkpoints."),
            ("Compare formats", "Compare paperback, accessible EPUB and a web edition for discoverability, accessibility, production effort and long-term access."),
            ("Metadata exercise", "Draft a concise product record for a fictional second edition. Include title, contributor, edition, language, publisher, publication date, format and identifier fields."),
            ("Rights scenario", "A manuscript includes a photograph copied from a website with no licence information. State the steps to establish whether it can be used and what alternatives are available."),
            ("Distribution plan", "Recommend a distribution mix for a small academic press serving local and international readers. Explain how libraries, booksellers and direct online access might complement one another."),
            ("Explain publishing risk", "Using the idea that every title is a prototype, explain why a publisher cannot know sales in advance. Discuss how editorial selection, marketing, print quantity and a backlist can manage, but not remove, that risk."),
            ("Prepare an editorial brief", "Write a short brief for a proposed local-history title. Define its intended audience, scope, format, key contributors and the checks needed before commissioning."),
            ("Plan production quality checks", "Create a checklist for reviewing page proofs and a digital edition before release. Include content accuracy, permissions, metadata, accessibility and file validation."),
            ("Compare distribution routes", "A small press has limited funds and readers in several regions. Compare direct sales, booksellers, wholesalers and library supply, and justify a practical combination."),
            ("Review a publishing agreement", "List the rights, formats, territories, term, payment and responsibilities you would clarify before signing an author's publishing agreement. Explain why each matters."),
        ],
        "quiz": [
            ("What does an ISBN identify?", ["A specific eligible book publication or product form", "The author's copyright in every country", "A reader's library account", "A book's subject classification"], 0, "ISBNs identify book products; they do not establish copyright ownership."),
            ("Why can print and EPUB editions have different ISBNs?", ["They are distinct product forms", "One has no title", "ISBNs identify readers", "Digital books cannot have metadata"], 0, "Different formats or editions can be distinct products under ISBN rules."),
            ("Which activity is part of editorial development?", ["Assessing and improving a manuscript for its audience", "Assigning a Wi-Fi address", "Cataloguing an archive box", "Calculating network latency"], 0, "Editorial development helps shape and prepare a manuscript for publication."),
            ("Before reusing a third-party image, a publisher should:", ["Check rights, licence, permissions and attribution requirements", "Assume everything online is free", "Remove the image's creator credit", "Change its file name only"], 0, "Reuse needs rights clearance and compliance with applicable licence terms."),
            ("Open access means:", ["Access is made openly available under stated terms", "Copyright and licensing never apply", "The work needs no metadata", "The publisher has no costs"], 0, "Open access describes availability; rights and licences still matter."),
            ("What is a production proof used for?", ["Checking the composed work before release", "Replacing an author contract", "Setting a router's address", "Assigning library borrowing fines"], 0, "Proof review catches content and production errors before publication."),
            ("Which is an important digital publishing check?", ["Format validity and accessibility", "Only the cover colour", "Whether the file name is short", "Whether the author has social media"], 0, "Validation and accessibility checks help readers use digital publications."),
            ("A distribution strategy should consider:", ["Audience, channels, format requirements and availability", "Only the publisher's logo", "No metadata", "The reader's password"], 0, "Distribution plans connect a product with its intended readers and channels."),
        ],
        "references": [
            ("International ISBN Agency. The International ISBN System: User's Manual.", "Consult the official agency for current rules on ISBN assignment and product identification.", "https://www.isbn-international.org/content/isbn-users-manual"),
            ("World Intellectual Property Organization. Copyright.", "An introductory and official source on copyright concepts and international context.", "https://www.wipo.int/copyright/en/"),
            ("W3C. EPUB 3.3.", "The W3C specification for the EPUB 3.3 publication format.", "https://www.w3.org/TR/epub-33/"),
            ("Greco, A. N. The Book Publishing Industry. 3rd ed., Routledge, 2021.", "A broad overview of publishing markets, economics and industry structure.", "https://www.routledge.com/The-Book-Publishing-Industry/Greco/p/book/9780367415240"),
        ],
    },
    "BIS 2205": {
        "title": "Management of Information Organisation",
        "source_notes": [
            "management of information notes",
            "session 1 of management",
            "session 2 of management",
        ],
        "outcomes": [
            "Explain core management functions and how they coordinate an information organisation.",
            "Apply planning, organising, staffing, leading and control to a library or information centre.",
            "Describe human-resource activities that support effective information services.",
        ],
        "slides": [
            ("Management in information organisations", "Libraries, archives, records centres and information services coordinate people, collections, technology, facilities and finances to meet user and institutional goals. Management provides a framework for decision-making, problem-solving, coordination and service evaluation.", "A library with useful collections can still underperform if staff roles, service priorities and resources are not coordinated."),
            ("The management process", "The course notes describe linked functions: planning, organising, staffing, directing or leading, controlling, evaluation and improvement. Goals guide plans; plans assign work and resources; monitoring identifies gaps and informs adjustments.", "For a reading campaign, define the outcome, assign staff, schedule activities, monitor participation and revise the approach."),
            ("Planning and organising", "Planning sets objectives, priorities, actions, resources and timeframes. Organising groups tasks, defines reporting relationships and coordinates people and assets. Both should reflect the organisation's mission and its changing environment.", "A new digital service needs a plan for audience, staff skills, equipment, training, budget and ongoing support."),
            ("Staffing and leadership", "Human-resource management includes workforce planning, recruitment and selection, induction, training and development, performance support, rewards and employee relations. Leadership communicates direction, motivates staff and supports collaboration.", "A skills audit can reveal that cataloguing staff need training before a new metadata system is introduced."),
            ("Control, evaluation and improvement", "Control compares actual performance with plans, identifies variance and supports corrective action. Evaluation considers whether objectives and user needs were met. Feedback should inform the next planning cycle rather than being collected without action.", "If service hours are expanded but access remains low, review user needs, staffing and communication before deciding what to change."),
        ],
        "practice": [
            ("Apply management functions", "A college library plans to launch an information-literacy programme. Show how planning, organising, staffing, directing and controlling each contribute."),
            ("Prepare a staffing plan", "A new digital repository will require metadata, user support and technical maintenance. Identify the roles and skills needed and explain how a training plan could address gaps."),
            ("Compare management and leadership", "Explain how management functions and leadership behaviours complement each other during a major change to library services."),
            ("Handle a performance gap", "A service's target is to answer 90% of requests within two working days, but it currently answers 65%. Describe how a manager should investigate, support staff and evaluate corrective action."),
            ("Plan staff development", "Create a short professional-development plan for cataloguing staff adopting a new descriptive standard. Include needs assessment, learning activities and follow-up evaluation."),
            ("Turn a goal into an action plan", "A library wants to improve access to electronic resources. Set one measurable objective and outline actions, responsible roles, resources and a review date."),
            ("Design service measures", "Choose three indicators for evaluating an information-literacy programme. Explain what each indicator measures and how its results could inform improvement."),
            ("Plan a fair recruitment process", "A library is recruiting a digital-services assistant. Identify the job requirements, fair selection steps, interview evidence and induction support needed."),
            ("Respond to staff concerns", "Staff are worried about a proposed change to service hours. Describe how a manager could gather evidence, communicate the reasons, involve staff and review the effect of the change."),
            ("Prioritise a limited budget", "A unit has funding for only two of these needs: staff training, updated computers, extended opening hours and a new database. Explain what evidence and user needs should guide the decision and how it should be communicated."),
        ],
        "quiz": [
            ("Which sequence best reflects the management process in the notes?", ["Goals, planning, organising, staffing, leading, controlling and evaluation", "Recruitment, printing, pricing and shelving", "Searching, indexing, borrowing and returning", "Appraisal, accession, boxing and disposal"], 0, "The notes connect organisational goals to management functions and later evaluation."),
            ("Planning primarily establishes:", ["Objectives, priorities, actions, resources and timeframes", "Only staff job titles", "A list of past mistakes", "The library's classification notation"], 0, "Planning decides what the organisation seeks to achieve and how resources will be used."),
            ("Organising in a library involves:", ["Coordinating tasks, people and resources to carry out plans", "Removing every reporting relationship", "Avoiding budgets", "Replacing service evaluation"], 0, "Organising structures work and resources so the plan can be implemented."),
            ("Which is a human-resource management activity?", ["Recruitment, training and performance support", "Classifying a book by subject", "Routing an internet packet", "Assigning an ISBN"], 0, "HRM includes staffing, selection, development and performance-related work."),
            ("Why assess training needs before arranging staff development?", ["To target learning to actual skill gaps and service goals", "To avoid setting objectives", "To guarantee promotion", "To replace staff feedback"], 0, "A needs assessment connects training to role requirements and identified gaps."),
            ("Controlling compares:", ["Actual performance with plans or standards", "A catalogue with a book cover", "One staff member's personality with another", "A budget with the weather"], 0, "Control checks progress, identifies variance and supports corrective action."),
            ("Evaluation is most useful when it:", ["Informs decisions and the next improvement cycle", "Collects data without review", "Avoids organisational objectives", "Replaces all planning"], 0, "Evaluation should inform adjustments and future planning."),
            ("A manager responding to missed service targets should first:", ["Investigate causes and support appropriate corrective action", "Blame staff without evidence", "Delete the target", "Stop collecting information"], 0, "Evidence-based management examines causes and responds constructively."),
        ],
        "references": [
            ("Robbins, S. P., and Coulter, M. Management. 15th ed., Pearson, 2021.", "A general management text covering planning, organising, leading and controlling.", "https://www.pearson.com/en-us/subject-catalog/p/management/P200000006355"),
            ("OpenStax. Principles of Management.", "An open educational text for core management concepts, functions and organisational practice.", "https://openstax.org/details/books/principles-management"),
            ("International Organization for Standardization. ISO 15489-1:2016, Information and documentation - Records management.", "A foundational standard for records-management principles and controls.", "https://www.iso.org/standard/62542.html"),
            ("Choo, C. W. The Knowing Organization: How Organizations Use Information to Construct Meaning, Create Knowledge, and Make Decisions. 2nd ed., Oxford University Press, 2006.", "A conceptual reference on organisational information use and decision-making.", "https://global.oup.com/academic/product/the-knowing-organization-9780195176780"),
            ("Davenport, T. H. Information Ecology: Mastering the Information and Knowledge Environment. Oxford University Press, 1997.", "A framework for managing information environments, people, practices and technology.", "https://global.oup.com/academic/product/information-ecology-9780195111686"),
            ("NISO. Information Standards and Best Practices.", "Use NISO resources to explore standards supporting interoperable information services.", "https://www.niso.org/standards"),
        ],
    },
    "BIS 2206": {
        "title": "Archives Administration",
        "source_notes": ["archives notes"],
        "outcomes": [
            "Explain archival principles of provenance, original order and context.",
            "Apply appraisal, arrangement, description and access controls to records.",
            "Plan responsible archival services, preservation and risk management.",
        ],
        "slides": [
            ("Archives, records and archival context", "Records document activities and retain value as evidence or information. Archival practice preserves context, provenance and relationships, not merely isolated files. Records may be analogue or digital and may have administrative, legal, cultural or research value.", "A set of committee minutes is more meaningful when its creator, date range, related agendas and decision-making context are described."),
            ("Appraisal and acquisition", "Appraisal identifies records with continuing value and informs retention or transfer decisions. Consider functions, legal requirements, evidential value, research value, duplication, risks, rights and available preservation capacity. Document decisions and authority.", "Before accepting a digital collection, confirm ownership, restrictions, file inventory, integrity, sensitivity and realistic preservation responsibilities."),
            ("Arrangement and description", "Arrangement establishes and documents relationships among records while respecting provenance and original order where meaningful. Description proceeds from collection or fonds to series and items as needed, using consistent identifiers and contextual information.", "A fonds may be arranged into series for governance, finance and correspondence, with dates and relationships documented."),
            ("Access, privacy and reference", "Access balances the public interest, user needs, donor or legal restrictions, privacy and cultural protocols. Restrictions should be specific, documented, authorised and reviewed. Reference services help users discover materials and understand how to cite them.", "A restricted personnel series can have a recorded review date and an access decision process rather than an indefinite unexplained closure."),
            ("Digital stewardship and security", "Digital archives need reliable ingest, fixity checks, preservation metadata, access controls, backups and documented storage management. Security protects records from unauthorised change while preserving evidence and providing authorised access.", "On ingest, calculate a checksum, store it with the file inventory, and periodically verify that the stored file remains unchanged."),
        ],
        "practice": [
            ("Appraise a collection", "An organisation offers ten years of reports, draft duplicates and personal employee files. Identify the questions and stakeholders needed before accepting or rejecting any part."),
            ("Arrange records", "Propose a simple series-level arrangement for a community association's minutes, membership records, event files and financial records. Explain how you preserve provenance."),
            ("Write a description", "Draft a short collection description with creator, date range, extent, scope and content, access conditions and an identifier. Mark missing facts for follow-up."),
            ("Review a restriction", "A donor requests that every item be closed for 50 years. Explain what evidence and policy should inform a proportionate, reviewable access decision."),
            ("Plan digital ingest", "List a safe digital-ingest sequence from transfer to access copy. Include inventory, malware precautions, fixity, metadata, restricted files and preservation storage."),
            ("Assess a proposed transfer", "A department offers boxes of mixed records with unclear ownership and personal information. Identify the questions, documentation and stakeholders to consult before accepting the transfer."),
            ("Describe records at multiple levels", "A collection contains governance, finance and event records. Explain how you would describe the collection and its series so users can understand both context and relationships."),
            ("Make a responsible access decision", "A researcher requests a personnel file that may contain private information. Describe how you would check applicable rules, document the decision, communicate it and set a review point if access is restricted."),
            ("Compare archival and non-archival material", "A transfer includes official meeting minutes, duplicate working copies and unrelated personal papers. Explain how provenance, function, value and ownership would inform appraisal of each group."),
            ("Plan digital continuity", "An archive stores important digital records on managed storage. Propose a continuity plan covering file inventories, integrity checks, backups, access controls and documentation of any changes."),
        ],
        "quiz": [
            ("Provenance refers mainly to:", ["The records' creator and context of creation", "The colour of a storage box", "A file's download speed", "A reader's topic preference"], 0, "Provenance links records to their creator and context."),
            ("Why is original order considered?", ["It may preserve evidence of how the creator used and maintained records", "It always means sort alphabetically", "It replaces description", "It proves every item is authentic"], 0, "Original order can reveal functional relationships but must be assessed in context."),
            ("Appraisal should consider:", ["Value, legal duties, context, risk and preservation capacity", "Only file size", "Only the donor's preferred title", "Only current popularity"], 0, "Appraisal is a documented, contextual decision about continuing value and responsibility."),
            ("A restriction should ideally be:", ["Authorised, specific, documented and reviewable", "Unexplained and permanent", "Applied to unrelated collections", "Kept out of all records"], 0, "Transparent and reviewable controls make access decisions accountable."),
            ("A checksum helps archivists:", ["Detect whether a digital file has changed", "Describe the author's occupation", "Assign a shelf colour", "Translate a title"], 0, "Fixity checks compare checksums to detect change or corruption."),
            ("Arrangement should preserve:", ["Meaningful relationships and archival context", "Only file names", "A single universal order", "The donor's private password"], 0, "Arrangement documents relationships while respecting context and provenance."),
            ("Which is an appropriate digital ingest action?", ["Create an inventory and verify file integrity", "Open every unknown file without safeguards", "Delete restriction metadata", "Skip ownership checks"], 0, "Inventory and integrity verification are core responsible ingest activities."),
            ("Archival description supports:", ["Discovery and understanding of records in context", "Changing the original evidence", "Replacing appraisal", "Automatic public access"], 0, "Description helps users find and interpret records but does not by itself determine access."),
        ],
        "references": [
            ("International Council on Archives. ISAD(G): General International Standard Archival Description. 2nd ed., 2000.", "A reference for multilevel archival description and contextual relationships.", "https://www.ica.org/resource/isadg-general-international-standard-archival-description-second-edition/"),
            ("International Council on Archives. Principles of Access to Archives, 2012.", "Guidance on transparent access policies, restrictions and service responsibilities.", "https://www.ica.org/resource/principles-of-access-to-archives/"),
            ("International Organization for Standardization. ISO 15489-1:2016, Information and documentation - Records management.", "Useful for understanding records-management controls before archival transfer.", "https://www.iso.org/standard/62542.html"),
            ("National Archives and Records Administration. Digital Preservation.", "Practical public-sector information on digital preservation and managing electronic records.", "https://www.archives.gov/preservation/electronic-records"),
        ],
    },
    "BIS 2207": {
        "title": "Preservation and Conservation of Information Resources",
        "source_notes": ["Paper 2026", "disaster management 2022 BIS", "inks docx"],
        "outcomes": [
            "Distinguish preventive preservation from interventive conservation.",
            "Assess environmental, handling, biological and digital preservation risks.",
            "Develop a proportionate preservation and emergency-response plan.",
        ],
        "slides": [
            ("Paper as an information material", "Paper is a manufactured writing support with a history distinct from papyrus and parchment. The uploaded notes trace paper-making from China through its spread to Europe and describe early rag papers made from fibres such as linen, hemp and cotton. Paper may be handmade or machine-made.", "When assessing a historical document, identify its paper type and condition before selecting storage or handling measures."),
            ("Paper manufacture and condition", "Handmade rag paper production involved sorting and preparing rags, pulping fibres, forming sheets and drying them. Manufacturing choices and later storage influence strength, flexibility, colour and susceptibility to damage. Record observations instead of assuming all paper behaves alike.", "Compare a handmade sheet with a later machine-made sheet and note evidence about texture, thickness, damage and use."),
            ("Inks and their interaction with paper", "Ink combines a colourant such as pigment or dye with a carrier or binding medium. The notes classify inks by period and composition, including carbon ink and inks made from natural or metallic materials. Some inks may fade; others may chemically damage their paper support.", "Carbon ink uses carbon particles and a binder; assess the ink and the paper separately because a stable pigment does not guarantee a stable support."),
            ("Disaster management for collections", "A disaster may be natural or human-made and can exceed an organisation's response capacity. The notes emphasise risk reduction and a cycle that includes mitigation, preparedness, response and recovery. Planning, early warning, contacts, supplies and clear responsibilities reduce avoidable loss.", "A water incident plan should prioritise life safety, stabilise the area, identify affected collections and record recovery decisions."),
            ("Preventive care and conservation decisions", "Preservation reduces risks through safe handling, suitable storage, monitoring and preparedness. Conservation treatment addresses an individual object and should be evidence-based, documented and carried out by a trained person. Do not apply untested cleaning agents or repairs to fragile materials.", "Photograph and document an item's condition before arranging specialist treatment."),
        ],
        "practice": [
            ("Compare paper types", "Using the uploaded paper notes, compare handmade and machine-made paper. Describe likely differences in manufacture and identify what physical evidence you would record during examination."),
            ("Explain paper-making stages", "Outline the sequence for producing handmade rag paper from raw material to finished sheet. Explain why preparing fibres and drying matter to the final material."),
            ("Compare inks", "Compare carbon-based ink with a dye or metallic ink in terms of composition, appearance and possible interaction with paper. Identify why treatment decisions require material assessment."),
            ("Apply the disaster cycle", "A leaking pipe threatens a library store. Give one action for mitigation, preparedness, response and recovery, and explain why staff safety comes first."),
            ("Make a preservation decision", "A brittle handwritten page has a tear and fading marks. List the observations and documentation needed before treatment, and state when you would refer it to a conservator."),
            ("Assess a storage environment", "A paper collection is stored near an exterior wall with changing temperature and signs of damp. Identify the risks to investigate and propose preventive steps that can be monitored over time."),
            ("Plan safe handling for display", "A fragile manuscript is requested for a short exhibition. Describe the checks, support, handling arrangements, display conditions and monitoring you would plan before approving access."),
            ("Compare prevention and treatment", "A collection has repeated dust exposure and one torn document. Separate preventive actions for the collection from treatment decisions for the individual document."),
            ("Conduct a condition survey", "Design a simple condition-survey record for a group of paper items. Include identifiers, observed damage, location, urgency, photographs or notes, and recommended follow-up."),
            ("Respond to water damage", "A water leak affects part of a library store. Describe the safe first response, how you would identify affected materials, what information to record and when to seek conservation advice."),
        ],
        "quiz": [
            ("Which fibre sources are named in the notes for rag paper?", ["Linen, hemp and cotton", "Glass, copper and wool", "Sand, clay and stone", "Plastic, rubber and nylon"], 0, "The notes describe linen and hemp in earlier rag papers and cotton at a later period."),
            ("Paper differs from papyrus and parchment because paper is:", ["A manufactured sheet made through a fibre-processing process", "A naturally occurring metal", "A form of digital storage", "Always made from wood only"], 0, "The notes explain paper as a product of a manufacturing process."),
            ("What are two broad ink components?", ["A pigment or dye and a carrier or binding medium", "A shelf mark and a barcode", "A network node and a router", "A title and an edition statement"], 0, "The ink notes describe colourant and a carrier or binder."),
            ("Why can some inks contribute to paper deterioration?", ["Their chemical composition can interact with the paper support", "All inks dissolve every paper instantly", "Ink has no contact with paper", "Paper is unaffected by any material"], 0, "The notes state that inks can occasionally cause deterioration of their paper support."),
            ("Which sequence best represents the disaster-management cycle?", ["Mitigation, preparedness, response, recovery", "Accession, cataloguing, shelving, lending", "Planning, printing, pricing, marketing", "Search, browse, click, download"], 0, "The disaster notes describe mitigation, preparedness, response and recovery."),
            ("What should be the first priority during a collection emergency?", ["Human life and safety", "The order of shelf marks", "The catalogue's colour scheme", "Replacing every damaged item"], 0, "Safe response protects people before collection recovery."),
            ("Why document condition before treatment?", ["To support informed decisions and a record of change", "To make damage appear worse", "To avoid consulting specialists", "To replace all preservation planning"], 0, "Condition documentation supports assessment, accountability and later review."),
            ("Which is an example of preparedness?", ["Maintaining response contacts, supplies and an agreed plan", "Waiting until a flood to assign roles", "Storing boxes beside a leaking pipe", "Applying household chemicals to unknown inks"], 0, "Preparedness establishes resources and responsibilities before an incident."),
        ],
        "references": [
            ("Northeast Document Conservation Center. Preservation Leaflets.", "Practical guidance on storage, environment, emergency planning and care of collections.", "https://www.nedcc.org/free-resources/preservation-leaflets/overview"),
            ("Library of Congress. Preservation Directorate.", "A professional reference for preservation programs, collection care and conservation.", "https://www.loc.gov/preservation/"),
            ("International Organization for Standardization. ISO 11799:2015, Document storage requirements for archive and library materials.", "A standard reference for storage facilities and conditions for archival and library collections.", "https://www.iso.org/standard/63810.html"),
            ("International Organization for Standardization. ISO 14721:2012, Open archival information system (OAIS) - Reference model.", "A conceptual model for long-term digital information preservation and access.", "https://www.iso.org/standard/57284.html"),
        ],
    },
}

ADDITIONAL_QUIZ_QUESTIONS = {
    "BIS 2201": [
        ("A library catalogue primarily describes:", ["The holdings of a particular library and how to locate them", "Every book ever published", "Only the library's staff", "A publisher's future sales"], 0, "A library catalogue is an organised inventory and key to a library's resources."),
        ("Which catalogue can show holdings from more than one library?", ["A union catalogue", "A shelf label", "A circulation file", "A book review"], 0, "A union catalogue represents resources from multiple libraries."),
        ("What is technical reading before cataloguing?", ["Examining an item's parts and sources for reliable descriptive evidence", "Reading only its cover colour", "Assigning a borrower", "Estimating its market price"], 0, "Technical reading uses the item's sources to identify accurate descriptive details."),
        ("A catalogue code is best described as:", ["A set of rules guiding consistent catalogue description and entries", "A library Wi-Fi password", "A publisher's price list", "A list of shelf locations without rules"], 0, "Cataloguing codes guide cataloguers in preparing consistent records and access points."),
        ("Which catalogue form is usually easiest to update continuously?", ["An online catalogue", "A printed book catalogue", "A fixed microform catalogue", "A closed card drawer"], 0, "An online catalogue can be updated without reprinting or replacing physical files."),
        ("Descriptive cataloguing is mainly concerned with:", ["Identifying and describing the resource", "Determining only its subject", "Choosing a borrowing period", "Repairing its binding"], 0, "Descriptive cataloguing records attributes that distinguish the item."),
        ("Subject cataloguing helps users search by:", ["What the resource is about", "The height of the shelving", "The name of the borrower", "The colour of a catalogue card"], 0, "Subject cataloguing analyses intellectual content and provides subject access."),
        ("A cross-reference in a catalogue helps a user:", ["Move from a variant or related term to an authorised access point", "Calculate a book's age", "Replace the title page", "Find a library's electricity bill"], 0, "References connect variant forms and guide users to useful headings."),
        ("In classification, notation is:", ["The symbols used to represent a class or subject position", "The book's table of contents", "A list of authors", "A catalogue's publication date"], 0, "Notation expresses a class in a form that can be arranged and used for shelving."),
        ("A call number is useful because it:", ["Identifies a resource's position in a collection", "Summarises every chapter", "Names its publisher", "Replaces all subject headings"], 0, "A call number helps locate an item within the library."),
        ("A specific classification is intended to:", ["Place a work at a narrower, more detailed subject level", "Group every subject into one class", "Describe the author's biography", "Replace bibliographic description"], 0, "Specific classification uses finer subdivisions to represent narrower topics."),
        ("Which item is a likely chief source for a book's title and responsibility statement?", ["The title page", "A reader's handwritten note", "The library receipt", "The back of a shelf"], 0, "The title page is a preferred source for key bibliographic statements."),
        ("Why should catalogue entries follow a shared code?", ["To improve consistency and retrieval across records", "To make all books identical", "To stop users searching by title", "To avoid examining materials"], 0, "Shared rules make entries more consistent and easier to search and interpret."),
    ],
    "BIS 2202": [
        ("An information retrieval system is designed to:", ["Store, organise and retrieve information relevant to a user's need", "Print books without metadata", "Manage staff payroll only", "Replace every research question"], 0, "Information retrieval connects stored information with user queries."),
        ("An index is:", ["A systematically arranged guide to information within a document or collection", "A complete book itself", "A publisher's contract", "A library's annual budget"], 0, "An index points users to topics or entries in a larger information source."),
        ("An abstract is most useful for:", ["Quickly understanding a work's topic and scope", "Identifying a book's shelf location only", "Setting a network address", "Proving copyright ownership"], 0, "An abstract concisely summarises a work so users can judge its relevance."),
        ("A bibliography differs from a library catalogue because it:", ["Can list works beyond one library's holdings", "Contains only shelf numbers", "Cannot include books", "Is always an index to one chapter"], 0, "A bibliography lists sources and is not necessarily restricted to one collection."),
        ("A semi-automated retrieval system combines:", ["Human effort with mechanical tools", "Only cloud servers", "No records or tools", "A publisher and a printer"], 0, "Semi-automated systems use both human work and mechanical aids."),
        ("Which query uses OR effectively?", ["(catalogue OR catalog) AND libraries", "catalogue AND libraries AND history", "catalogue NOT library", "catalogue ONLY"], 0, "OR combines alternative terms for the same concept."),
        ("Why use a phrase search?", ["To find words together in a specific sequence", "To remove all synonyms", "To return every record", "To replace an abstract"], 0, "Phrase searching can improve precision when the exact wording matters."),
        ("If a search returns too few relevant results, a useful adjustment is to:", ["Add synonyms or broaden one concept", "Add more restrictive AND terms", "Exclude the main topic", "Stop recording the search"], 0, "Broadening carefully can improve recall when relevant records are missed."),
        ("Recall is concerned with:", ["How many relevant items a search retrieves from all relevant items", "How attractive a results page looks", "How many databases a library owns", "How old a catalogue is"], 0, "Recall measures the proportion of relevant material retrieved."),
        ("Precision is concerned with:", ["How many retrieved items are relevant", "How many staff use a database", "The length of a search string", "The number of subject headings in a library"], 0, "Precision measures the proportion of retrieved items that are relevant."),
        ("A search strategy should record the database and:", ["The date, exact query, limits and screening decisions", "Only the user's first name", "The computer's colour", "Unrelated search terms"], 0, "These details make the process transparent and easier to reproduce."),
        ("Which is a strong reason to use a subject database?", ["Its indexing and scope may better match a discipline-specific question", "It guarantees every source is correct", "It removes the need to assess evidence", "It searches only one website"], 0, "Databases provide organised coverage that can suit particular research topics."),
        ("When evaluating a web source, check its:", ["Author, evidence, date, purpose and publication context", "Font size only", "Number of advertisements only", "File name only"], 0, "Evaluation considers authority, evidence, currency, purpose and context."),
    ],
    "BIS 2203": [
        ("A network node is:", ["A connected device that can send or receive data", "A catalogue subject heading", "A paper fibre", "A publishing contract"], 0, "Nodes include computers, printers, servers and networking devices."),
        ("A packet is:", ["A smaller unit into which network data can be divided for transmission", "A printed catalogue", "A staff training plan", "A book's edition statement"], 0, "Networks carry data in packets across communication links."),
        ("Which is a benefit of computer networking?", ["Sharing resources such as printers and storage", "Preventing all communication", "Removing the need for any security", "Making every device independent"], 0, "Resource sharing can reduce duplication and improve access."),
        ("A LAN usually covers:", ["A limited local area such as a room, building or campus", "Every country in the world", "Only one printed page", "A publisher's entire supply chain"], 0, "A local area network serves a geographically limited environment."),
        ("A router is primarily used to:", ["Forward traffic between networks", "Display catalogue cards", "Bind paper sheets", "Assign subject headings"], 0, "Routers connect networks and forward traffic between them."),
        ("A switch commonly connects devices within:", ["A local area network", "A bibliography", "A paper-making process", "A subject index"], 0, "Switches connect local network devices and forward frames."),
        ("Which topology connects each device to a central device?", ["Star", "Ring", "Bus", "Mesh only"], 0, "In a star topology, devices connect to a central hub or switch."),
        ("A communication protocol defines:", ["Rules for exchanging data between devices", "Rules for cataloguing only", "A printer's colour", "The order of library shelves"], 0, "Protocols establish formats and procedures for network communication."),
        ("Why is network resource sharing useful in a library?", ["Multiple users can access shared services and equipment", "It removes all network administration", "It prevents information retrieval", "It means devices need no addresses"], 0, "Shared network resources improve access and can reduce duplicated equipment."),
        ("Which device commonly provides wireless network access to clients?", ["Wireless access point", "Book trolley", "Card catalogue", "Barcode label"], 0, "An access point connects wireless clients to a network."),
        ("A modem is associated with:", ["Modulating and demodulating signals for a communication link", "Assigning subject terms", "Editing a manuscript", "Storing archival descriptions"], 0, "A modem adapts signals for transmission over a communications medium."),
        ("Why segment a network?", ["To separate traffic and limit unnecessary access between groups", "To remove all routing", "To make every device public", "To prevent troubleshooting"], 0, "Segmentation can improve management, performance and access control."),
        ("A sensible first response to a single device losing connectivity is to:", ["Check its link, wireless connection and local settings systematically", "Publish its password", "Disable every security setting", "Replace the whole network"], 0, "A structured check begins with the affected device and nearby connection."),
    ],
    "BIS 2204": [
        ("Why is each new book title described as a prototype in the publishing trade?", ["Its exact market response is uncertain before publication", "Every title is a standard mass-produced item", "Readers must buy it in advance", "It has no production stages"], 0, "A new title has uncertain demand and is not identical to a proven commodity."),
        ("High risk in publishing is closely related to:", ["Uncertain sales and the difficulty of knowing demand in advance", "Guaranteed sales for every title", "No competition", "Having no editorial costs"], 0, "Publishers invest before knowing how many readers will buy a title."),
        ("Which stage normally happens before copy-editing?", ["Acquisition or editorial selection", "Retail returns", "Library shelving", "Sales reporting"], 0, "A manuscript is acquired or selected before it moves through editing."),
        ("Copy-editing primarily improves:", ["Accuracy, consistency, clarity and adherence to a style", "The book's network connection", "The library's opening hours", "The title's ISBN digits"], 0, "Copy-editing prepares text for clear and consistent production."),
        ("What is a proof used for?", ["Checking the composed work before final release", "Choosing a library classification number", "Setting a book's borrowing period", "Negotiating a staff promotion"], 0, "Proofreading identifies errors after composition and before publication."),
        ("Why does a publisher create metadata before distribution?", ["To support identification, discovery, ordering and sales", "To replace editing", "To hide the publication from readers", "To remove format information"], 0, "Accurate metadata supports the book trade and discovery channels."),
        ("A wholesaler typically helps:", ["Distribute books between publishers and retail or library channels", "Edit every author's manuscript", "Set library subject headings", "Create a network protocol"], 0, "Wholesalers support the supply chain by moving books to buyers or retailers."),
        ("A backlist is:", ["Previously published titles that remain available for sale", "A list of rejected manuscripts only", "A printer's equipment inventory", "An index of chapter headings"], 0, "Backlist titles can continue to generate sales after initial publication."),
        ("Why is marketing important to a new title?", ["It helps the intended audience discover and assess the book", "It guarantees every reader will buy it", "It replaces editorial review", "It assigns copyright"], 0, "Marketing communicates the book's value to potential readers and channels."),
        ("Which is a likely fixed cost in book production?", ["Initial editorial and design work", "The cost of each extra copy only", "A reader's library card", "The book's subject heading"], 0, "Some production costs are incurred before copies are printed or distributed."),
        ("Why does a print run require a demand estimate?", ["Too many copies raise inventory costs while too few may limit availability", "A print run determines the author's name", "All titles have identical demand", "It replaces a distribution plan"], 0, "Print quantity is a risk decision under uncertain demand."),
        ("Which activity belongs to distribution?", ["Making the finished title available through selected sales or access channels", "Choosing the author's topic", "Creating a subject heading", "Writing a staff appraisal"], 0, "Distribution delivers the publication to readers through relevant channels."),
        ("A publisher should clear third-party permissions:", ["Before using protected content in the publication", "After deleting the creator's name", "Only after a book is sold", "Never, if an image is online"], 0, "Rights and permissions should be checked before incorporating protected material."),
    ],
    "BIS 2205": [
        ("Management in an information organisation coordinates:", ["People, resources and activities to achieve service goals", "Only the colour of the building", "Books without users", "Networks without staff"], 0, "Management brings organisational resources together to meet agreed goals."),
        ("Which is a planning task?", ["Setting objectives and deciding actions and resources", "Recording a completed loan only", "Repairing a book spine", "Choosing a catalogue card colour"], 0, "Planning defines goals, priorities and the means to achieve them."),
        ("Which function assigns tasks and structures responsibilities?", ["Organising", "Abstracting", "Indexing", "Publishing"], 0, "Organising arranges work, people and resources."),
        ("Staffing includes:", ["Recruiting, selecting, inducting and developing employees", "Assigning ISBNs to books", "Forwarding packets", "Choosing subject headings"], 0, "Staffing is an HR function that ensures suitable people and skills are available."),
        ("Directing or leading supports:", ["Communication, motivation and coordination toward goals", "Only the storage of books", "The creation of a thesaurus", "The printing of catalogues"], 0, "Leadership guides and motivates people as they carry out organisational work."),
        ("A manager uses control to:", ["Compare performance with plans and take corrective action", "Avoid all measures", "Replace organisational goals", "Remove staff responsibilities"], 0, "Control checks progress and helps address performance gaps."),
        ("Why are management functions interrelated?", ["Each function supports and informs the others", "Planning happens only after closure", "Staffing replaces evaluation", "Control makes goals unnecessary"], 0, "Management functions form a connected process rather than isolated tasks."),
        ("Workforce planning helps an information centre:", ["Anticipate the roles and skills needed for services", "Determine a book's paper fibre", "Choose a search operator", "Set a network topology"], 0, "Workforce planning aligns staffing capacity with organisational needs."),
        ("A performance appraisal should:", ["Use clear expectations and constructive evidence-based feedback", "Rely only on rumours", "Never discuss development", "Replace all supervision"], 0, "Fair performance support uses expectations, evidence and development planning."),
        ("Induction helps a new employee:", ["Understand the organisation, role, policies and work practices", "Set the library's classification scheme alone", "Avoid learning procedures", "Replace all future training"], 0, "Induction introduces staff to their role and organisation."),
        ("A manager identifies a training need by:", ["Comparing required role skills with current capability", "Choosing a course at random", "Ignoring system changes", "Considering only seniority"], 0, "A needs assessment connects learning to actual service and skill requirements."),
        ("Why is communication important to leading staff?", ["It clarifies direction, responsibilities and feedback", "It eliminates the need for plans", "It guarantees there will be no conflict", "It replaces evaluation"], 0, "Clear communication supports coordination and shared understanding."),
        ("Evaluation should lead to:", ["Evidence-informed adjustments and improved future planning", "Data collection without review", "A permanent freeze on services", "Removal of all objectives"], 0, "Evaluation helps managers improve services and future plans."),
    ],
    "BIS 2206": [
        ("Archives preserve records mainly because they have:", ["Continuing evidential or informational value", "The newest paper colour", "The highest retail price", "The shortest title"], 0, "Archives are retained for enduring evidence, information or research value."),
        ("A record becomes an archival record when it is:", ["Selected for continuing preservation according to its value and policy", "Immediately placed in any box", "Copied into a catalogue", "Borrowed by a student"], 0, "Appraisal and selection identify records for continuing preservation."),
        ("Provenance helps explain:", ["Who created or accumulated records and in what context", "The printer's ink colour only", "The current shelf temperature", "The network speed"], 0, "Provenance connects records with their creator and context."),
        ("Original order can be valuable because it:", ["May preserve relationships established by the records' creator", "Always means alphabetical order", "Removes the need for arrangement", "Makes all records public"], 0, "Original order can provide evidence of how records were used and related."),
        ("Appraisal is the process of:", ["Assessing records' value and disposition or preservation decisions", "Writing a book review", "Assigning a network address", "Preparing a publisher's invoice"], 0, "Appraisal evaluates records for retention, transfer or authorised disposition."),
        ("A finding aid is designed to:", ["Describe archival materials and help users discover them", "Replace the original records", "Determine staff salaries", "List only book prices"], 0, "Finding aids provide structured information about archival collections."),
        ("Why use multilevel archival description?", ["To describe context from a collection level down to relevant series or items", "To remove creator information", "To publish every restricted file", "To avoid identifiers"], 0, "Multilevel description shows relationships between levels of records."),
        ("An access restriction should be:", ["Authorised, documented, specific and reviewed", "Indefinite without explanation", "Applied to unrelated materials", "Hidden from all staff"], 0, "Documented and reviewable restrictions support accountable access decisions."),
        ("Accessioning records should document:", ["Transfer details, creator, extent, rights and custody", "Only the colour of the box", "A visitor's password", "The network router model"], 0, "Accession documentation establishes control and transfer context."),
        ("Why maintain archival context in a description?", ["It supports authenticity, interpretation and discovery", "It changes the records' original content", "It guarantees unrestricted access", "It replaces appraisal"], 0, "Context helps users understand records and their relationships."),
        ("A digital archive should verify fixity to:", ["Detect unexpected changes to stored files", "Assign a classification number", "Set borrowing periods", "Choose a paper size"], 0, "Fixity checks identify accidental or unauthorised file changes."),
        ("Which action supports reference service?", ["Clarifying a user's question and guiding them to relevant records", "Changing archival evidence", "Ignoring access restrictions", "Removing finding aids"], 0, "Reference work helps users discover and use archival materials responsibly."),
        ("A preservation plan should include:", ["Priorities, responsibilities, resources and review arrangements", "Only a list of titles", "A permanent closure notice", "No risk assessment"], 0, "Planning provides a framework for sustainable care and response."),
    ],
    "BIS 2207": [
        ("Paper is described in the notes as:", ["A manufactured writing material formed through processing fibres", "A naturally occurring metal", "A network transmission protocol", "A type of catalogue code"], 0, "The notes distinguish paper as a manufactured material from papyrus and parchment."),
        ("Which materials were used for rag paper?", ["Linen, hemp and cotton", "Iron, glass and copper", "Silk, stone and plastic", "Clay, sand and wool"], 0, "The paper notes mention linen and hemp earlier and cotton later."),
        ("In handmade paper production, sorting and preparing rags occurs:", ["Before forming and drying the sheet", "After a book is catalogued", "After the paper is shelved", "Only during disaster recovery"], 0, "Fibre preparation is an early stage in making a handmade sheet."),
        ("What is carbon ink commonly made from?", ["Carbon particles such as lampblack or soot with a binder", "Paper fibres and water only", "A classification notation", "A book's publication metadata"], 0, "The notes describe carbon particles and a binding agent such as gum Arabic or animal glue."),
        ("The binder in carbon ink helps:", ["Keep carbon particles suspended and adhered to paper", "Create a shelf mark", "Set the book's edition", "Make paper waterproof in every case"], 0, "The binder supports suspension and adhesion of the pigment particles."),
        ("Why assess ink and paper together?", ["Ink may be inseparable from and may contribute to deterioration of its paper support", "They are unrelated materials", "Paper never deteriorates", "Ink always protects a page"], 0, "The notes emphasise the interaction between ink and its paper support."),
        ("Which is a preservation threat to paper collections?", ["Water, unsuitable environment or poor handling", "Accurate description", "A finding aid", "A documented access policy"], 0, "Environmental and handling risks can damage paper-based materials."),
        ("Mitigation means:", ["Reducing the likelihood or impact of a disaster before it occurs", "Repairing records after every event", "Ignoring known hazards", "Removing emergency contacts"], 0, "Mitigation seeks to lessen disaster risk in advance."),
        ("Preparedness includes:", ["Plans, training, contacts, supplies and assigned roles", "Waiting for the event to decide who responds", "Deleting the collection inventory", "Exposing staff to hazards"], 0, "Preparedness establishes resources and responsibilities before an emergency."),
        ("During response to a disaster, staff should first:", ["Protect people and follow safe response procedures", "Handle every wet item immediately", "Ignore building hazards", "Discard all affected materials"], 0, "Human safety is the first priority in an emergency."),
        ("Recovery focuses on:", ["Stabilising collections and restoring services after the incident", "Creating the hazard", "Avoiding documentation", "Changing catalogue headings"], 0, "Recovery restores safe conditions, collections and services."),
        ("Why document disaster actions?", ["To support accountability, learning and future prevention", "To hide response decisions", "To replace the emergency plan", "To avoid reviewing outcomes"], 0, "Documentation helps assess outcomes and improve future readiness."),
        ("A fragile, torn page should be repaired with:", ["Advice from a trained conservator using appropriate materials", "Household pressure-sensitive tape", "Any available glue", "A stapler through the text"], 0, "Untrained repairs can cause additional damage; seek qualified preservation advice."),
    ],
}

for course_code, course in COURSES.items():
    course["quiz"].extend(ADDITIONAL_QUIZ_QUESTIONS[course_code])


RESOURCE_TYPES = (
    ("slides", "Study Slides"),
    ("practice_questions", "Practice Questions"),
    ("quizzes", "Quizzes"),
    ("references", "References"),
)


def escape(value):
    return html.escape(str(value), quote=True)


def ordered_quiz(quiz):
    ordered = []
    for index, (question, choices, answer, explanation) in enumerate(quiz, start=1):
        shift = (index - 1) % len(choices)
        ordered.append(
            (question, choices[shift:] + choices[:shift], (answer - shift) % len(choices), explanation)
        )
    return ordered


def render_quiz(quiz):
    rendered = []
    for index, (question, choices, _answer, _explanation) in enumerate(ordered_quiz(quiz), start=1):
        options = "".join(f"<li>{escape(choice)}</li>" for choice in choices)
        rendered.append(
            f"""<article class="question"><h3>{index}. {escape(question)}</h3>
            <ol type="A">{options}</ol></article>"""
        )
    return "".join(rendered)


def render_page(unit, course, kind):
    title = dict(RESOURCE_TYPES)[kind]
    introduction = {
        "slides": "A structured lecture deck with concepts, applied examples and revision checkpoints.",
        "practice_questions": "Ten course-specific questions and applied tasks for independent practice.",
        "quizzes": "A self-check quiz with answer explanations. Try each question before opening its feedback.",
        "references": "A curated starting bibliography of standards, textbooks and authoritative online resources.",
    }[kind]

    if kind == "slides":
        sections = "".join(
            f"""
            <section class="slide">
              <p class="eyebrow">SLIDE {index:02d}</p>
              <h2>{escape(heading)}</h2>
              <p>{escape(body)}</p>
              <aside><strong>Applied example</strong><br>{escape(example)}</aside>
            </section>"""
            for index, (heading, body, example) in enumerate(course["slides"], start=1)
        )
        content = f"""
          <section><h2>Learning outcomes</h2><ul>{''.join(f'<li>{escape(item)}</li>' for item in course['outcomes'])}</ul></section>
          <div class="slide-grid">{sections}</div>
          <section><h2>Revision checkpoint</h2><p>Summarise the workflow in your own words, define the key terms, and apply them to one example from your institution or community.</p></section>"""
    elif kind == "practice_questions":
        questions = "".join(
            f"""<article class="question"><h3>{index}. {escape(question)}</h3>
            <p>{escape(task)}</p></article>"""
            for index, (question, task) in enumerate(course["practice"], start=1)
        )
        content = f"""
          <section><h2>How to use this set</h2><p>Attempt each task independently first. State assumptions, support your reasoning with course concepts, and consult your notes after completing the questions.</p></section>
          <section><h2>Questions and applied tasks</h2>{questions}</section>
          <section><h2>Reflection</h2><p>Identify one answer that would change if the user, legal context or available resources were different. Explain why.</p></section>"""
    elif kind == "quizzes":
        questions = render_quiz(course["quiz"])
        content = f"""
          <section><h2>Instructions</h2><p>Choose the best answer for each question. This handout intentionally does not reveal the answer key. Use the interactive Quizzes page in the learning hub to submit your answers and receive your marks.</p></section>
          <section><h2>Self-assessment</h2>{questions}</section>
          <section><h2>Reflection</h2><p>Mark your selected letters as you work, then submit the full set in the interactive quiz page to review your result.</p></section>"""
    else:
        references = "".join(
            f"""<article class="reference"><h3>{escape(citation)}</h3><p>{escape(note)}</p>
            <p><a href="{escape(url)}" target="_blank" rel="noopener noreferrer">Open source</a></p></article>"""
            for citation, note, url in course["references"]
        )
        content = f"""
          <section><h2>Recommended sources</h2><p>Use these sources as starting points. Check the latest edition, institutional access and applicable local policies before relying on a standard or technical requirement.</p>{references}</section>
          <section><h2>Good practice when citing</h2><ul><li>Record the edition and publication date you actually consulted.</li><li>Use your institution's required citation style consistently.</li><li>Distinguish standards and official guidance from commentary.</li><li>Check whether a web page has been updated since you accessed it.</li></ul></section>"""

    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="description" content="{escape(introduction)}">
  <title>{escape(title)} - {escape(course['title'])}</title>
  <style>
    :root {{ color-scheme: light; font-family: Inter, "Segoe UI", Arial, sans-serif; color: #24233a; background: #f5f4fa; }}
    * {{ box-sizing: border-box; }}
    body {{ margin: 0; line-height: 1.65; }}
    header {{ padding: 38px max(22px, calc((100% - 980px) / 2)); color: white; background: linear-gradient(125deg, #34215f, #7252a9); }}
    header p {{ margin: 8px 0 0; color: #e7def6; }}
    .code {{ display: inline-block; padding: 5px 10px; border: 1px solid #ffffff75; border-radius: 20px; font-size: .82rem; font-weight: 700; letter-spacing: .06em; }}
    h1 {{ max-width: 800px; margin: 14px 0 0; font-size: clamp(1.8rem, 5vw, 2.8rem); line-height: 1.15; }}
    main {{ max-width: 980px; margin: 28px auto; padding: 0 20px 50px; }}
    .intro, section, .question, .reference, .slide {{ margin: 16px 0; padding: 22px; background: white; border: 1px solid #e8e4ef; border-radius: 14px; box-shadow: 0 5px 20px #31234a0b; }}
    .intro {{ border-left: 5px solid #805bc0; }}
    h2 {{ margin: 0 0 12px; color: #4a3470; font-size: 1.25rem; }}
    h3 {{ margin: 0 0 10px; font-size: 1rem; }}
    p {{ margin: 8px 0; }}
    li {{ margin: 7px 0; }}
    .slide-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 390px), 1fr)); gap: 14px; }}
    .slide {{ margin: 0; border-top: 4px solid #8767bd; }}
    .eyebrow {{ color: #8062ad; font-size: .76rem; font-weight: 800; letter-spacing: .09em; }}
    aside {{ margin-top: 16px; padding: 14px; border-radius: 9px; background: #f3eff9; }}
    summary {{ color: #5b4088; font-weight: 700; cursor: pointer; }}
    details {{ margin-top: 13px; padding: 12px; border-radius: 8px; background: #f7f5fa; }}
    ol[type="A"] {{ padding-left: 25px; }}
    a {{ color: #5b4088; font-weight: 650; }}
    footer {{ padding: 20px; text-align: center; color: #6a6475; font-size: .86rem; }}
    @media print {{ :root {{ background: white; }} body {{ font-size: 11pt; }} header {{ padding: 24px; print-color-adjust: exact; }} main {{ margin: 12px auto; }} section, .question, .reference, .slide {{ break-inside: avoid; box-shadow: none; }} details > * {{ display: block; }} }}
  </style>
</head>
<body>
  <header>
    <span class="code">{escape(unit.code)} · YEAR 2 · SEMESTER 1</span>
    <h1>{escape(title)}</h1>
    <p>{escape(course['title'])}</p>
  </header>
  <main>
    {content}
  </main>
  <footer>Information Science Learning Hub · Prepared for guided study and independent revision</footer>
</body>
</html>"""


class Command(BaseCommand):
    help = "Create or refresh detailed Year 2 Semester 1 course resources."

    @transaction.atomic
    def handle(self, *args, **options):
        created_count = 0
        updated_count = 0
        question_count = 0
        practice_question_count = 0
        for code, course in COURSES.items():
            if len(course["practice"]) != 10:
                raise CommandError(f"{code} must define exactly 10 practice questions.")
            practice_question_count += len(course["practice"])

            try:
                unit = Unit.objects.get(code=code, year__icontains="2", semester__icontains="1")
            except Unit.DoesNotExist as error:
                raise CommandError(
                    f"Expected Year 2 Semester 1 unit {code} was not found. "
                    "Check the unit's code, year and semester in Django admin."
                ) from error
            except Unit.MultipleObjectsReturned as error:
                raise CommandError(f"More than one Year 2 Semester 1 unit uses code {code}.") from error

            quiz, _ = Quiz.objects.get_or_create(
                unit=unit,
                title=f"{unit.code} Quiz",
                defaults={"is_published": True},
            )

            for index, (prompt, choices, answer, explanation) in enumerate(
                ordered_quiz(course["quiz"]),
                start=1,
            ):
                QuizQuestion.objects.update_or_create(
                    quiz=quiz,
                    order=index,
                    defaults={
                        "unit": unit,
                        "topic": course["title"],
                        "prompt": prompt,
                        "option_a": choices[0],
                        "option_b": choices[1],
                        "option_c": choices[2],
                        "option_d": choices[3],
                        "correct_option": "ABCD"[answer],
                        "explanation": explanation,
                    },
                )
                question_count += 1
            QuizQuestion.objects.filter(
                quiz=quiz,
                order__gt=len(course["quiz"]),
            ).delete()

            for resource_type, label in RESOURCE_TYPES:
                title = f"{code} - {label} - Year 2 Semester 1"
                description = (
                    f"Detailed {label.lower()} for {course['title']}. "
                    f"Based on uploaded notes: {', '.join(course['source_notes'])}. "
                    "Includes course-specific concepts, applied activities and revision guidance."
                )
                resource, created = LearningResource.objects.get_or_create(
                    unit=unit,
                    title=title,
                    defaults={"resource_type": resource_type, "description": description},
                )
                if created:
                    created_count += 1
                else:
                    updated_count += 1
                    if resource.file:
                        resource.file.delete(save=False)

                resource.resource_type = resource_type
                resource.description = description
                filename = f"{code.lower().replace(' ', '-')}-{resource_type}.html"
                resource.file.save(filename, ContentFile(render_page(unit, course, resource_type).encode("utf-8")), save=False)
                resource.save()

        self.stdout.write(
            self.style.SUCCESS(
                f"Year 2 Semester 1 materials ready: {created_count} created, "
                f"{updated_count} refreshed; {practice_question_count} practice questions and "
                f"{question_count} quiz questions saved "
                f"across {len(COURSES)} units."
            )
        )
