# 🎮 AI Game Generator

An AI-powered multi-agent game generation system that creates playable games in:

* Python Pygame
* HTML5 Canvas JavaScript

The project automatically:

* Understands a game brief
* Designs gameplay
* Generates assets
* Builds code
* Validates outputs
* Repairs broken builds

---

# 🚀 Features

## Multi-Agent Architecture

The system uses multiple AI agents working together:

* Planner Agent
* Designer Agent
* Code Builder Agent
* Validator Agent
* Repair Agent

---

## Supported Outputs

### Python Pygame

Generates:

```text
artifacts/games/python/game.py
```

### HTML5 Canvas JavaScript

Generates:

```text
artifacts/games/js/index.html
```

---

# ⚙️ Installation

## 1. Clone Repository

```bash
git clone <your-repo-url>
cd project
```

---

## 2. Create Virtual Environment

### Windows

```bash
python -m venv venv
venv\Scripts\activate
```

### Linux / Mac

```bash
python3 -m venv venv
source venv/bin/activate
```

---

## 3. Install Dependencies

```bash
pip install -r requirements.txt
```

Or manually:

```bash
pip install pygame pillow requests python-dotenv jsonschema
```

---

# 🔑 Environment Variables

Create a `.env` file:

```env
OPENROUTER_API_KEY=your_openrouter_key
OPENROUTER_MODEL=deepseek/deepseek-chat-v3-0324:free
OPENROUTER_BASE_URL=https://openrouter.ai/api/v1
```

---

# ▶️ Running The Project

Run:

```bash
python run.py
```

Example:

```text
Enter game brief:
Build a zombie survival game with shooting and score system.
```

---

# 🧠 Pipeline Flow

```text
User Prompt
    ↓
Planner Agent
    ↓
Designer Agent
    ↓
Asset Generator
    ↓
Code Builder
    ↓
Validator
    ↓
Repair Agent
    ↓
Final Output
```

---

# 🛠 Generated Files

## Python Game

```text
artifacts/games/python/game.py
```

Run:

```bash
python artifacts/games/python/game.py
```

---

## JavaScript Game

```text
artifacts/games/js/index.html
```

Open in browser:

```text
Double click index.html
```

---

# 🖼 Generated Assets

```text
artifacts/assets/
```

Generated:

* player.png
* enemy.png
* background.png
* ui_panel.png

---

# 📜 Logs

```text
artifacts/logs/
```

Includes:

| File              | Purpose               |
| ----------------- | --------------------- |
| plan.json         | Planner output        |
| design.json       | Design specification  |
| builds.json       | Generated build paths |
| validation.json   | Validation results    |
| final_result.json | Final pipeline output |
| llm_calls.json    | LLM request logs      |
| code_builder.log  | Builder debug logs    |

---

# ✅ Validation System

The project validates:

* Syntax
* Runtime execution
* Smoke testing
* Asset existence
* JSON schema

---

# 🔁 Repair System

If validation fails:

```text
Validation Failed
    ↓
Repair Agent
    ↓
Regenerate Broken Code
    ↓
Revalidate
```

---

# 🎯 Example Prompts

## Snake Game

```text
Build a snake game using Python pygame with score system and sound effects.
```

## Zombie Survival

```text
Build a zombie survival game with shooting, enemies, health system, and score tracking.
```

## Platformer

```text
Build a 2D platformer game with jumping, enemies, coins, and level progression.
```

---

# 🧩 Technology Stack

| Technology   | Purpose            |
| ------------ | ------------------ |
| Python       | Backend            |
| Pygame       | Python game engine |
| HTML5 Canvas | Browser games      |
| OpenRouter   | LLM provider       |
| Pillow       | Asset generation   |
| JSON Schema  | Validation         |
| Requests     | API communication  |

---

# 📈 Future Improvements

Planned features:

* Multiplayer support
* Physics engine
* Better asset generation
* Gameplay evaluation AI
* Screenshot testing
* Web dashboard
* Cloud deployment
* Procedural world generation
* Real sound generation

---

# 🧪 Smoke Testing

Generated Python games support:

```bash
python game.py --smoke-test
```

Used internally for validation.

---

# 🔥 Current Capabilities

✅ AI game planning
✅ Multi-agent architecture
✅ JavaScript game generation
✅ Python game generation
✅ Asset generation
✅ Validation pipeline
✅ Automatic repair loop
✅ Logging system
✅ Schema validation

---

# 📌 Notes

* If assets fail to load, fallback shapes are rendered.
* The system supports retry-based code generation.
* Broken builds can automatically regenerate.

---

# 👨‍💻 Author

Himanshu

AI + Game Generation Project
