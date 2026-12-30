  
- [x] Tâche 01 : État de l'art  
Réaliser un état de l'art sur le sujet en vous appuyant sur des articles scientifiques. Même si vous utilisez l'IA, il n'y a pas de problème, mais il faut impérativement vérifier chaque référence sur Google Scholar, ResearchGate et Semantic Scholar. L'état de l'art doit présenter les solutions existantes ainsi que les avancées récentes sur les différents concepts du sujet : les MES intelligents (AI-MES) et la prédiction de goulots d'étranglement par séries temporelles, l'inspection visuelle textile (Deep Learning et VLM), le dispatch intelligent / optimisation sous contraintes, ainsi que les systèmes multi-agents (Agentic AI).  
  
- [x] Tâche 02 : Étude de l'existant et cadrage métier (WRCHAT.ARDK / Itihad Group)  
Analyser en détail le workflow de WRCHAT.ARDK (Dispatch, Kitting, WIP, QC P3, Livraison), la structure des événements QR/NFC ainsi que les contraintes opérationnelles auprès de votre encadreur chez Itihad Group (Abdelmalek Chetta). Définir clairement les cas d'usage prioritaires et les métriques d'évaluation pour chaque volet (MAE pour la prédiction des retards, mAP et AUROC pour l'inspection visuelle, taux de respect des délais pour le dispatch).  
  
- [x] Tâche 03 : Préparation des datasets et du simulateur QR/NFC  
Récupérer, explorer et préparer les datasets de référence prévus pour le projet : Garments Worker Productivity (Kaggle), Fabric Defects Dataset (Kaggle), IndustrialTextileDataset (Hugging Face), Garment_condition_spots et label_fault (Hugging Face). En parallèle, commencer la conception du simulateur d'événements QR/NFC WRCHAT-ARDK afin de disposer de flux de données réalistes pour le développement et les tests.  [[2 sim files]] ,[[jsonl vs json]] ,[[sim files]] 
  
- [x] Tâche 04 : Conception de l'architecture globale et mise en place de l'environnement  
Proposer une première architecture événementielle reliant les quatre volets du projet (séries temporelles avec LightGBM/TFT, vision par ordinateur avec YOLOv11/PatchCore/Qwen2.5-VL, smart dispatch avec XGBoost/GNN et Google OR-Tools, et orchestration multi-agents sous LangGraph avec validation humaine) sur la stack FastAPI, Redis Streams et Docker. Préparer également votre dépôt Git et l'environnement technique de base (Python, PyTorch, Docker).

---

# WRCHAT.ARDK — GitHub Repository Structure

- apps/ - user applications : contains the interfaces used by the poeple interaction with the MES, workshops(mobile/) , HQ(web/)

- backend/ - core MES applications : contains the main business logic of the manifacturing execution system

    1. gatway/ - the API entry point : receives requests from the web and mobile applications and routs them to the appropriate backend functionality

    2. modules/ - contains the MES business domains:  
        Folder	        Purpose
        /----------------------------------------------------------------------------
        - auth/	        Authentication and access control
        - products/	    Products, models, variants, BOM and manufacturing processes
        - procurement/	Purchase orders and material purchasing
        - suppliers/	    Supplier management
        - inventory/	    Stock management and stock movements
        - production/	    Manufacturing orders, lots and milestones
        - resources/	    Workshops, sewing lines, operators and capacities
        - traceability/	QR/NFC identification and tracking
        - quality/	    Inspections, defects and non-conformities
        - logistics/	    Material and product movements

    3. common/ - contains reusable backend functionality, such as database connections, authentication utilities, logging, exceptions and shared helpers.

- ai/ - airificial intelligence components : conrains the four ai volets with each module containing its own training, inference, preprocessing and evaluation.
    Folder	        Purpose
    /----------------------------------------------------------------------------
    - bottleneck/	    LightGBM delay prediction and shadow TFT experiments
    - vision/	        YOLOv11 defect detection, PatchCore anomaly detection and Qwen2.5-VL inspection
    - dispatch/	    XGBoost/GNN scoring and dispatch recommendations
    - agents/	        LangGraph multi-agent coordination

- optimization/ - operations reaserch and optimization
    - scheduling/ -             production scheduling
    - resource_allocation/:     Assigning production orders to workshops and sewing lines.
    - load_splitting/:          Splitting lots into compatible sublots such as -A and -B.
    - constraints/:             Capacity, material, affinity and production constraints.
    - solvers/:                 Optimization solver implementations, including Google OR-Tools CP-SAT.

- services/ - runtime services : contains independently executable backend services that connect to business modules, ai components and event infrastructure
    - gateway_api/ -    fastapi inference and bisuness api service
    - workers/   -      background xonsumers processing Redis events and executing ai inference
    - agents/ -         runtime orchestration of langgraph agents and their workflows

- contracts/ - shared communication definitions : defines the structures and formats used when components exchange information

sumulator/ - manufacturing simlation : contains the existing modular simulator
it allows to test the MES and AI components without depending on real workshop operations.

- infrastructure/ - technical infrastructure : contains the configuration needed to run the system
    Folder/file	        Purpose
    /-------------------------------------------------------------------
    docker/	            Dockerfiles and container configurations
    redis/	            Redis configuration and stream initialization
    postgres/	        PostgreSQL initialization
    storage/	        Object storage configuration
    docker-compose.yml	Starts and connects infrastructure services

- /databases - database structure
    - migrations/ : database schema changes overtime.
    - schemas/ : sql schema definitions
    - seeds/ : initial data for development and testing

- data/ - project datasets : contains the datasets used by the MES, simulator and AI models
    - raw/: Original data.
    - processed/: Cleaned and transformed data.
    - simulated/: Generated manufacturing data.
    - datasets_metadata/: Dataset descriptions and metadata.

- models/ - medel artifacts and registry : stores model references and version information
    - registry/ : model registration and version information
    - metadata/ : model configurations, evaluation metrics and artifact information
large model weights should generally be stored in external object storage rather than directly in git

- scripts/ - utility scripts : contains standalone scripts for administrative and developement tasks
    - audit_tables.py: Validate structured datasets.
    - audit_vision.py: Audit computer vision datasets.
    - seed_database.py: Populate the development database.
    - export_metrics.py: Export evaluation results.

- tests/ - automated testing : separates tests according to what they validate
   - unit/	            Individual functions and modules
   - integration/	    Communication between components
   - contracts/	        API and event contract validation
   - ai/	            AI model tests
   - optimization/	    Solver and constraint tests
   - simulator/	        Simulation tests
   - e2e/	            Complete system workflows


- docs/ - technical documentation
    - architecture/:        System architecture.
    - requirements/:        Functional and non-functional requirements.
    - database/:            Database documentation.
    - api/:                 API specifications.
    - ai/:                  AI model documentation.
    - diagrams/:            UML, BPMN and architecture diagrams.
    - data_card.md:         Dataset documentation.
    - deployment.md:        Installation and deployment instructions.

- .github/ - github automation : contains github actions workflows for automated testing, linting and docker builds

![alt text](image.png)