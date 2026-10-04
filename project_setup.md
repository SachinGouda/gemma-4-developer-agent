To succeed in this competition, you need to build an autonomous coding agent packaged inside a submission.zip archive. The competition harness evaluates your agent on real-world software engineering tasks (similar to SWE-Bench) by giving it a repository, letting it navigate, read, and edit files, and finally testing if its generated code fix passes validation tests.   
Kaggle

1. Core Submission Requirements
Your main deliverable is a submission.zip file with the following directory layout:   
Kaggle

submission.zip
├── agent.yaml                  # Root agent config (REQUIRED)
├── configs/
│   └── sampling.yaml           # Generation/sampling parameters
├── prompts/
│   ├── system.md               # System instructions
│   └── analyzer.md             # Task-specific or tool-specific prompts
├── sub_agents/
│   └── code_analyzer.yaml      # Optional sub-agents or AgentTools
├── adapters/                   # Optional PEFT LoRA adapter weights
│   └── main_lora/
│       ├── adapter_config.json
│       └── adapter_model.safetensors
└── skills/                     # ADK Skill directories (SKILL.md + scripts/resources)
    └── repo_navigation/
        ├── SKILL.md
        ├── scripts/
        └── resources/
Critical Rules to Keep in Mind
Model Selection: You must use gemma-4-31b-it-qat-w4a16-ct for all agents and sub-agents.

LoRA Adapters: You can fine-tune custom adapters (in .safetensors format) and attach them via adapter: adapter_name in your YAML configs.

Included Directives: Path resolutions must use !include prompts/system.md relative to the current file. No parent directory traversal (../) is allowed.   
Kaggle
+ 1

Time & Runtime Limits: Your agent gets a maximum budget of 12 hours to solve all evaluation tasks in sequence, running inside offline Kaggle L4x4 GPUs.   
Kaggle

2. Action Plan: How to Build Your Agent
1
Step 1: Set Up & Local Verification
Build a valid baseline first
Download the competition's starter kit and inspect HARNESS_README.md. Construct a minimal submission.zip containing an agent.yaml and a basic system prompt. Run local evaluations or submit a dummy agent to verify the pipeline produces a valid score without timing out or failing YAML parsing.

2
Step 2: Prompt Engineering & Navigation Workflow
Optimize how Gemma navigates the codebase
Design system instructions (prompts/system.md) that guide the Gemma 4 model to operate as a structured software engineer:

Locate: Use search_similar_code and get_code_neighbors to find relevant files/symbols.

Inspect: Read code blocks with read_file.

Verify: Run test commands using run_command to reproduce the bug.

Edit & Stage: Modify files using edit_file or write_file, and finalize with submit_patch().

3
Step 3: Graph Tool Integration & Retrieval
Leverage pre-computed embeddings and dependency graphs
Take advantage of the pre-built code graph tools:

Call search_similar_code(query=...) to convert the issue prompt into semantically relevant code symbols.

Use get_code_subgraph or get_code_neighbors to inspect caller/callee function structures before changing code.

4
Step 4: Fine-Tuning LoRA Adapters (Optional / Advanced)
Improve model tool use and code editing accuracy
Fine-tune LoRA adapters on agent trajectories or synthetic SWE-Bench datasets. Train Gemma 4 to output precise tool calls (such as clean edit_file string replacements) and attach your adapters under adapters/<name>/.

5
Step 5: Paper Track (Optional $35,000 Prize Pool)
Submit your research by November 12, 2026
If you develop novel code-graph retrieval methods, RL fine-tuning techniques, or agent execution benchmarks, document your approach in a 3,000-word paper draft to enter the optional Paper Track.

3. Key Deadlines
Milestone	Date (11:59 PM UTC)
Paper Track Deadline	November 12, 2026
Entry & Team Merger Deadline	November 25, 2026
Final Submission Deadline	December 2, 2026