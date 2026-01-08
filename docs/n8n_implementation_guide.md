# N8N Implementation Guide: Cartoon Series AI Production

## Overview

This guide breaks down the complex cartoon production workflow into **8 manageable N8N workflows** that work together.

```
┌─────────────────────────────────────────────────────────────────────┐
│                    CARTOON PRODUCTION SYSTEM                        │
│                                                                     │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌───────────┐   │
│  │  WORKFLOW 1 │  │  WORKFLOW 2 │  │  WORKFLOW 3 │  │ WORKFLOW 4│   │
│  │  Concept &  │──│  Story &    │──│  Asset      │──│ Animation │   │
│  │  Input      │  │  Script     │  │  Generation │  │ Generation│   │
│  └─────────────┘  └─────────────┘  └─────────────┘  └───────────┘   │
│                                                                     │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌───────────┐   │
│  │  WORKFLOW 5 │  │  WORKFLOW 6 │  │  WORKFLOW 7 │  │ WORKFLOW 8│   │
│  │  Audio      │──│  Assembly   │──│  QC &       │──│ Analytics │   │
│  │  Production │  │  & Editing  │  │  Publish    │  │ & Optimize│   │
│  └─────────────┘  └─────────────┘  └─────────────┘  └───────────┘   │
└─────────────────────────────────────────────────────────────────────┘
```

---

# WORKFLOW 1: Concept & Input

**Purpose**: Start new episode from manual input or auto-generation

```
Webhook → Airtable/Notion → Series Bible Check → Episode Concept → Store
```

## Step-by-Step N8N Setup

### Node 1: Webhook Trigger

| Setting        | Value                  |
| -------------- | ---------------------- |
| Node Type      | **Webhook**            |
| HTTP Method    | `POST`                 |
| Path           | `/episode/start`       |
| Response Mode  | **On Received**        |
| Authentication | (Optional) Header Auth |

**Test URL**: `https://your-n8n.com/webhook/episode/start`

**Expected Request Body**:

```json
{
  "source": "manual",
  "episode_number": 5,
  "concept": "A character learns about honesty",
  "season_arc": "friendship"
}
```

---

### Node 2: Airtable/Notion (Manual Input Storage)

| Setting        | Value                               |
| -------------- | ----------------------------------- |
| Node Type      | **Airtable** or **Notion**          |
| Operation      | **Create**                          |
| Table/Database | `Episode_Concepts`                  |
| Mapping        | Map webhook fields to table columns |

**Field Mapping**:

```javascript
// In "Set" node before Airtable
{
  "episode_number": "={{ $json.episode_number }}",
  "concept": "={{ $json.concept }}",
  "season_arc": "={{ $json.season_arc }}",
  "status": "concept_received",
  "created_at": "={{ $now.toISO() }}"
}
```

---

### Node 3: Series Bible Lookup

| Setting   | Value                                    |
| --------- | ---------------------------------------- |
| Node Type | **HTTP Request** or **Postgres**         |
| Operation | **GET**                                  |
| Purpose   | Fetch character constraints, story rules |

**If using Vector DB (Pinecone)**:

```javascript
// HTTP Request Node
{
  "method": "POST",
  "url": "https://your-pinecone-index/query",
  "authentication": "genericCredentialType",
  "body": {
    "vector": "{{ $json.embedding }}",
    "topK": 5,
    "includeMetadata": true
  }
}
```

---

### Node 4: Store Episode Concept

| Setting   | Value                       |
| --------- | --------------------------- |
| Node Type | **Postgres** or **MongoDB** |
| Operation | **Insert**                  |

**Postgres Insert**:

```sql
INSERT INTO episodes (
  episode_number,
  concept,
  season_arc,
  status,
  created_at
) VALUES (
  {{ $json.episode_number }},
  '{{ $json.concept }}',
  '{{ $json.season_arc }}',
  'concept_ready',
  NOW()
)
RETURNING id;
```

---

### Node 5: Trigger Workflow 2

| Setting   | Value                                       |
| --------- | ------------------------------------------- |
| Node Type | **HTTP Request**                            |
| Method    | `POST`                                      |
| URL       | `{{ $env.N8N_WEBHOOK_URL }}/story/generate` |
| Body      | Pass episode data forward                   |

```json
{
  "episode_id": "={{ $json.id }}",
  "episode_number": "={{ $json.episode_number }}",
  "concept": "={{ $json.concept }}"
}
```

---

## Complete Workflow 1 Diagram

```
┌──────────────┐      ┌──────────────┐      ┌──────────────┐
│   WEBHOOK    │ ───► │     SET      │ ───► │  AIRTABLE/   │
│  /episode/   │      │  (Map fields)│      │   NOTION     │
│    start     │      │              │      │  (Store)     │
└──────────────┘      └──────────────┘      └──────────────┘
                                                           │
                                                           ▼
┌──────────────┐      ┌──────────────┐      ┌──────────────┐
│    HTTP      │ ◄─── │   POSTGRES   │ ◄─── │   SERIES     │
│   REQUEST    │      │  (Insert     │      │   BIBLE      │
│ (Trigger WF2)│      │   Episode)   │      │   LOOKUP     │
└──────────────┘      └──────────────┘      └──────────────┘
```

---

# WORKFLOW 2: Story & Script Generation

**Purpose**: Generate full script with scene breakdown using GPT-4o/Claude

```
Webhook → GPT-4o Script → Parse Scenes → Generate Visual Prompts → Store
```

## Step-by-Step N8N Setup

### Node 1: Webhook Trigger

| Setting     | Value             |
| ----------- | ----------------- |
| Node Type   | **Webhook**       |
| HTTP Method | `POST`            |
| Path        | `/story/generate` |

---

### Node 2: Fetch Series Context

| Setting   | Value                                 |
| --------- | ------------------------------------- |
| Node Type | **Postgres** or **HTTP Request**      |
| Operation | **GET**                               |
| Purpose   | Get previous episodes, character data |

**SQL Query**:

```sql
SELECT * FROM episodes
WHERE episode_number < {{ $json.episode_number }}
ORDER BY episode_number DESC
LIMIT 3;
```

---

### Node 3: GPT-4o Script Generation

| Setting     | Value                   |
| ----------- | ----------------------- |
| Node Type   | **OpenAI** (Chat Model) |
| Model       | `gpt-4o`                |
| Max Tokens  | `4000`                  |
| Temperature | `0.7`                   |

**System Prompt**:

```
You are a scriptwriter for a children's cartoon series. Write scripts with:
- 300-1500 words
- 15-50 scenes
- 3-act structure (Setup, Conflict, Resolution)
- Age-appropriate dialogue
- Educational value when possible
- Clear visual descriptions for each scene

Output ONLY valid JSON with this structure:
{
  "title": "Episode Title",
  "scenes": [
    {
      "scene_number": 1,
      "setting": "classroom",
      "characters": ["Character1", "Character2"],
      "dialogue": "Dialogue text...",
      "action": "Stage directions...",
      "duration_seconds": 15
    }
  ],
  "timing": {
    "act1_end": 90,
    "act2_end": 420
  }
}
```

**User Prompt (in template)**:

```
Episode Concept: {{ $json.concept }}
Episode Number: {{ $json.episode_number }}
Previous Episodes Context:
{{ $json.previous_episodes }}

Series Bible Constraints:
{{ $json.series_bible }}

Generate a complete script for this episode.
```

---

### Node 4: Parse & Validate JSON

| Setting   | Value                                  |
| --------- | -------------------------------------- |
| Node Type | **Code** (JavaScript)                  |
| Purpose   | Parse GPT response, validate structure |

**Code**:

```javascript
// Parse GPT response
const response = $input.first().json.message.content;
let scriptData;

try {
  // Try to extract JSON from response
  const jsonMatch = response.match(/\{[\s\S]*\}/);
  if (jsonMatch) {
    scriptData = JSON.parse(jsonMatch[0]);
  } else {
    throw new Error("No JSON found in response");
  }

  // Validate structure
  if (!scriptData.scenes || !Array.isArray(scriptData.scenes)) {
    throw new Error("Invalid script structure");
  }

  // Add metadata
  scriptData.episode_id = $input.first().json.episode_id;
  scriptData.total_scenes = scriptData.scenes.length;
  scriptData.estimated_duration = scriptData.scenes.reduce(
    (sum, scene) => sum + (scene.duration_seconds || 10),
    0,
  );

  return { json: scriptData };
} catch (error) {
  // Return error for retry
  return {
    json: {
      error: true,
      message: error.message,
      raw_response: response,
    },
  };
}
```

---

### Node 5: Generate Visual Prompts (Loop)

| Setting   | Value               |
| --------- | ------------------- |
| Node Type | **Loop Over Items** |
| Property  | `scenes` array      |

For each scene, generate a visual prompt:

**Child Node: OpenAI (Visual Prompt)**

| Setting   | Value                             |
| --------- | --------------------------------- |
| Node Type | **OpenAI**                        |
| Model     | `gpt-4o`                          |
| Purpose   | Generate image generation prompts |

**Prompt Template**:

```
Create a detailed visual prompt for image/video generation based on this scene:

Setting: {{ $json.setting }}
Action: {{ $json.action }}
Characters: {{ $json.characters.join(', ') }}

Generate a prompt that includes:
- Art style specification
- Camera angle
- Lighting
- Color palette
- Character positions
- Mood/atmosphere

Output as a single paragraph prompt for Midjourney/Flux/Runway.
```

---

### Node 6: Store Script & Scenes

| Setting   | Value        |
| --------- | ------------ |
| Node Type | **Postgres** |
| Operation | **Insert**   |

**Insert Script**:

```sql
INSERT INTO scripts (
  episode_id,
  title,
  total_scenes,
  estimated_duration,
  script_data,
  created_at
) VALUES (
  {{ $json.episode_id }},
  '{{ $json.title }}',
  {{ $json.total_scenes }},
  {{ $json.estimated_duration }},
  '{{ JSON.stringify($json) }}'::jsonb,
  NOW()
)
RETURNING id;
```

---

### Node 7: Trigger Workflow 3

| Setting   | Value                                        |
| --------- | -------------------------------------------- |
| Node Type | **HTTP Request**                             |
| Method    | `POST`                                       |
| URL       | `{{ $env.N8N_WEBHOOK_URL }}/assets/generate` |

---

## Complete Workflow 2 Diagram

```
┌──────────────┐      ┌──────────────┐      ┌──────────────┐
│   WEBHOOK    │ ───► │   POSTGRES   │ ───► │   OPENAI     │
│ /story/      │      │  (Previous   │      │   GPT-4o     │
│   generate   │      │   Episodes)  │      │  (Script)    │
└──────────────┘      └──────────────┘      └──────────────┘
                                                      │
                                                      ▼
┌──────────────┐      ┌──────────────┐      ┌──────────────┐
│    HTTP      │ ◄─── │   POSTGRES   │ ◄─── │     CODE     │
│   REQUEST    │      │  (Store      │      │  (Parse &    │
│ (Trigger WF3)│      │   Script)    │      │   Validate)  │
└──────────────┘      └──────────────┘      └──────────────┘
                             │
                             └─────────────────┐
                                               │
                              ┌──────────────┴──────────────┐
                              │      LOOP OVER SCENES        │
                              └──────────────┬──────────────┘
                                             │
                                             ▼
                                    ┌──────────────┐
                                    │   OPENAI     │
                                    │ (Visual      │
                                    │  Prompts)    │
                                    └──────────────┘
```

---

# WORKFLOW 3: Asset Generation

**Purpose**: Generate character assets and backgrounds (with caching)

```
Webhook → Check Asset Cache → Generate New Assets → Store to S3
```

## Step-by-Step N8N Setup

### Node 1: Webhook Trigger

| Setting   | Value              |
| --------- | ------------------ |
| Node Type | **Webhook**        |
| Path      | `/assets/generate` |

---

### Node 2: Extract Scene Requirements

| Setting   | Value    |
| --------- | -------- |
| Node Type | **Code** |

```javascript
const scriptData = $input.first().json;

// Extract unique characters and settings
const characters = new Set();
const settings = new Set();

scriptData.scenes.forEach((scene) => {
  if (scene.characters) {
    scene.characters.forEach((char) => characters.add(char));
  }
  if (scene.setting) {
    settings.add(scene.setting);
  }
});

return {
  json: {
    episode_id: scriptData.episode_id,
    script_id: scriptData.script_id,
    characters: Array.from(characters),
    settings: Array.from(settings),
    scenes: scriptData.scenes,
  },
};
```

---

### Node 3: Check Character Cache

| Setting   | Value        |
| --------- | ------------ |
| Node Type | **Postgres** |
| Operation | **SELECT**   |

```sql
SELECT * FROM character_assets
WHERE character_name = ANY('{{ $json.characters }}'::text[])
AND status = 'ready'
AND created_at > NOW() - INTERVAL '30 days';
```

---

### Node 4: Filter Missing Assets

| Setting   | Value    |
| --------- | -------- |
| Node Type | **Code** |

```javascript
const needed = $input.first().json.characters;
const cached = $input.first().json.cached_characters || [];

const missing = needed.filter((char) => !cached.includes(char));

return {
  json: {
    cached_characters: cached,
    missing_characters: missing,
    needs_generation: missing.length > 0,
  },
};
```

---

### Node 5: IF Node (Branch)

| Setting   | Value                                        |
| --------- | -------------------------------------------- |
| Node Type | **IF**                                       |
| Condition | `{{ $json.needs_generation }}` equals `true` |

**TRUE branch** → Generate new assets
**FALSE branch** → Skip to next step

---

### Node 6: ComfyUI/Stable Diffusion API (Generate Characters)

| Setting   | Value                 |
| --------- | --------------------- |
| Node Type | **HTTP Request**      |
| Method    | `POST`                |
| URL       | Your ComfyUI endpoint |

**Request Body**:

```json
{
  "prompt": "{{ $json.character_description }}, cartoon style, consistent character design, white background",
  "negative_prompt": "blurry, distorted, extra fingers",
  "width": 512,
  "height": 512,
  "num_inference_steps": 30,
  "seed": "{{ $json.character_name }}{{ $json.episode_id }}"
}
```

---

### Node 7: Generate Expression Variations

| Setting   | Value                                                |
| --------- | ---------------------------------------------------- |
| Node Type | **Loop Over Items**                                  |
| Items     | `["happy", "sad", "angry", "surprised", "thinking"]` |

**Child Node: HTTP Request (ComfyUI)**

- Generate each expression for the character

---

### Node 8: Upload to S3/Storage

| Setting   | Value                                                              |
| --------- | ------------------------------------------------------------------ |
| Node Type | **AWS S3**                                                         |
| Operation | **Upload**                                                         |
| Bucket    | `cartoon-assets`                                                   |
| Key       | `characters/{{ $json.character_name }}/{{ $json.expression }}.png` |

---

### Node 9: Store Asset Metadata

| Setting   | Value        |
| --------- | ------------ |
| Node Type | **Postgres** |
| Operation | **INSERT**   |

```sql
INSERT INTO character_assets (
  character_name,
  expression,
  s3_key,
  status,
  created_at
) VALUES (
  '{{ $json.character_name }}',
  '{{ $json.expression }}',
  '{{ $json.s3_key }}',
  'ready',
  NOW()
);
```

---

### Node 10: Background Generation (Similar Flow)

Repeat the same process for background assets:

1. Check cache for settings (locations)
2. Generate new backgrounds if needed
3. Upload to S3
4. Store metadata

---

## Complete Workflow 3 Diagram

```
┌──────────────┐      ┌──────────────┐      ┌──────────────┐
│   WEBHOOK    │ ───► │     CODE     │ ───► │   POSTGRES   │
│ /assets/     │      │  (Extract    │      │  (Check      │
│   generate   │      │   Reqs)      │      │   Cache)     │
└──────────────┘      └──────────────┘      └──────────────┘
                                                      │
                                                      ▼
┌──────────────┐      ┌──────────────┐      ┌──────────────┐
│     IF       │ ◄─── │     CODE     │      │  (Cached     │
│  (Has Missing│      │  (Filter     │      │   Assets)    │
│   Assets?)   │      │   Missing)   │      │              │
└──────┬───────┘      └──────────────┘      └──────────────┘
       │
       ├─── TRUE ──► ┌──────────────┐      ┌──────────────┐
       │            │   HTTP       │ ───► │    LOOP      │
       │            │  (ComfyUI    │      │ (Expressions)│
       │            │   API)       │      │              │
       │            └──────────────┘      └──────┬───────┘
       │                                            │
       │            ┌──────────────┐                 │
       │            │   HTTP       │ ◄────────────────┘
       │            │  (ComfyUI    │
       │            │   Per Expr)  │
       │            └──────────────┘
       │                     │
       ▼                     ▼
┌──────────────┐      ┌──────────────┐
│   AWS S3     │ ───► │   POSTGRES   │
│  (Upload)    │      │  (Metadata)  │
└──────────────┘      └──────────────┘
```

---

# WORKFLOW 4: Animation Generation

**Purpose**: Generate animated clips using Runway/Kling/Luma APIs

```
Webhook → Queue Scenes → Parallel Generation → QC Check → Store
```

## Step-by-Step N8N Setup

### Node 1: Webhook Trigger

| Setting   | Value                 |
| --------- | --------------------- |
| Node Type | **Webhook**           |
| Path      | `/animation/generate` |

---

### Node 2: Classify Scene Types

| Setting   | Value    |
| --------- | -------- |
| Node Type | **Code** |

```javascript
const scenes = $input.first().json.scenes;

// Classify scenes by complexity
const keyScenes = scenes.filter(
  (s) =>
    s.characters &&
    s.characters.length > 0 &&
    s.dialogue &&
    s.dialogue.length > 50,
);

const ambientScenes = scenes.filter(
  (s) => !s.characters || s.characters.length === 0,
);

return {
  json: {
    episode_id: $input.first().json.episode_id,
    key_scenes: keyScenes,
    ambient_scenes: ambientScenes,
    total: scenes.length,
  },
};
```

---

### Node 3: Split by Type

| Setting   | Value                                         |
| --------- | --------------------------------------------- |
| Node Type | **Split Out**                                 |
| Property  | Split data into key_scenes and ambient_scenes |

---

### Node 4A: Key Scenes (Runway Gen-3)

| Setting   | Value                                  |
| --------- | -------------------------------------- |
| Node Type | **HTTP Request**                       |
| Method    | `POST`                                 |
| URL       | `https://api.runwayml.com/v1/generate` |

**Headers**:

```json
{
  "Authorization": "Bearer {{ $env.RUNWAY_API_KEY }}",
  "Content-Type": "application/json"
}
```

**Body**:

```json
{
  "promptText": "{{ $json.visual_prompt }}",
  "model": "gen3a_turbo",
  "duration": 5,
  "ratio": "1920:1080"
}
```

---

### Node 4B: Ambient Scenes (Pika Labs)

| Setting   | Value                           |
| --------- | ------------------------------- |
| Node Type | **HTTP Request**                |
| Method    | `POST`                          |
| URL       | `https://api.pika.art/generate` |

**Body**:

```json
{
  "prompt": "{{ $json.visual_prompt }}, loopable, ambient background",
  "duration": 10,
  "fps": 24,
  "width": 1920,
  "height": 1080
}
```

---

### Node 5: Poll for Completion

| Setting   | Value        |
| --------- | ------------ |
| Node Type | **Wait**     |
| Time      | `60` seconds |

Then check status:

| Setting   | Value                  |
| --------- | ---------------------- |
| Node Type | **HTTP Request**       |
| Method    | `GET`                  |
| URL       | `{{ $json.task_url }}` |

**Loop until status = "succeeded"**

---

### Node 6: Download Video

| Setting         | Value                    |
| --------------- | ------------------------ |
| Node Type       | **HTTP Request**         |
| Method          | `GET`                    |
| URL             | `{{ $json.output_url }}` |
| Response Format | **File**                 |

---

### Node 7: AI QC Check

| Setting   | Value                           |
| --------- | ------------------------------- |
| Node Type | **OpenAI** (with Vision)        |
| Model     | `gpt-4o`                        |
| Purpose   | Check for glitches, consistency |

**Prompt**:

```
Analyze this video frame for quality issues. Check:
1. Character face consistency
2. Glitches or artifacts
3. Extra/distorted limbs
4. Quality degradation

Respond with JSON:
{
  "pass": true/false,
  "issues": ["list of issues found"],
  "regenerate": true/false
}
```

---

### Node 8: Regenerate IF Failed

| Setting   | Value                                  |
| --------- | -------------------------------------- |
| Node Type | **IF**                                 |
| Condition | `{{ $json.regenerate }}` equals `true` |

With retry counter (max 3 attempts)

---

### Node 9: Upload to S3

| Setting   | Value                                                                       |
| --------- | --------------------------------------------------------------------------- |
| Node Type | **AWS S3**                                                                  |
| Operation | **Upload**                                                                  |
| Bucket    | `cartoon-episodes`                                                          |
| Key       | `episodes/{{ $json.episode_id }}/scenes/scene_{{ $json.scene_number }}.mp4` |

---

### Node 10: Update Scene Status

| Setting   | Value        |
| --------- | ------------ |
| Node Type | **Postgres** |

```sql
UPDATE scenes
SET
  video_url = '{{ $json.s3_url }}',
  status = 'ready',
  generated_at = NOW()
WHERE episode_id = {{ $json.episode_id }}
AND scene_number = {{ $json.scene_number }};
```

---

## Complete Workflow 4 Diagram

```
┌──────────────┐      ┌──────────────┐      ┌──────────────┐
│   WEBHOOK    │ ───► │     CODE     │ ───► │    SPLIT     │
│ /animation/  │      │  (Classify   │      │   (Key vs    │
│   generate   │      │   Scenes)    │      │   Ambient)   │
└──────────────┘      └──────────────┘      └──────┬───────┘
                                              │
                          ┌───────────────────┴───────────────────┐
                          │                                       │
                          ▼                                       ▼
                 ┌──────────────┐                        ┌──────────────┐
                 │   HTTP       │                        │   HTTP       │
                 │  (Runway     │                        │  (Pika       │
                 │   Gen-3)     │                        │   Labs)      │
                 └──────┬───────┘                        └──────┬───────┘
                        │                                      │
                        │    ┌─────────────────────────────────┤
                        │    │
                        ▼    ▼
                 ┌──────────────┐      ┌──────────────┐
                 │     WAIT     │ ───► │   HTTP       │
                 │  (Poll)      │      │  (Download)  │
                 └──────────────┘      └──────┬───────┘
                                               │
                                               ▼
                 ┌──────────────┐      ┌──────────────┐
                 │   OPENAI     │ ───► │     IF       │
                 │  (QC Vision) │      │  (Regenerate?)│
                 └──────────────┘      └──────┬───────┘
                                               │
                          ┌────────────────────┼────────────────────┐
                          │                    │                    │
                          ▼                    ▼                    ▼
                   ┌──────────────┐    ┌──────────────┐    ┌──────────────┐
                   │   AWS S3     │    │   AWS S3     │    │   AWS S3     │
                   │  (Upload)    │    │  (Upload)    │    │  (Upload)    │
                   └──────┬───────┘    └──────┬───────┘    └──────┬───────┘
                          │                    │                    │
                          └────────────────────┼────────────────────┘
                                               │
                                               ▼
                                    ┌──────────────┐
                                    │   POSTGRES   │
                                    │ (Update Status│
                                    └──────────────┘
```

---

# WORKFLOW 5: Audio Production

**Purpose**: Generate voice-overs, music, and SFX

```
Webhook → Generate Voices → Generate Music → Mix Audio → Store
```

## Step-by-Step N8N Setup

### Node 1: Webhook Trigger

| Setting   | Value             |
| --------- | ----------------- |
| Node Type | **Webhook**       |
| Path      | `/audio/generate` |

---

### Node 2: Extract Dialogue

| Setting   | Value    |
| --------- | -------- |
| Node Type | **Code** |

```javascript
const scriptData = $input.first().json;
const dialogueByCharacter = {};

scriptData.scenes.forEach((scene) => {
  const character = scene.characters[0] || "narrator";
  if (!dialogueByCharacter[character]) {
    dialogueByCharacter[character] = [];
  }
  if (scene.dialogue) {
    dialogueByCharacter[character].push({
      scene_number: scene.scene_number,
      text: scene.dialogue,
    });
  }
});

return {
  json: {
    episode_id: scriptData.episode_id,
    dialogue_by_character: dialogueByCharacter,
  },
};
```

---

### Node 3: ElevenLabs Voice Generation

| Setting   | Value                                                              |
| --------- | ------------------------------------------------------------------ |
| Node Type | **HTTP Request**                                                   |
| Method    | `POST`                                                             |
| URL       | `https://api.elevenlabs.io/v1/text-to-speech/{{ $json.voice_id }}` |

**Headers**:

```json
{
  "xi-api-key": "{{ $env.ELEVENLABS_API_KEY }}",
  "Content-Type": "application/json"
}
```

**Body**:

```json
{
  "text": "{{ $json.text }}",
  "model_id": "eleven_multilingual_v2",
  "voice_settings": {
    "stability": 0.5,
    "similarity_boost": 0.75
  }
}
```

**Voice ID Mapping** (in Set node before):

```javascript
{
  "character1": "xyz123...",  // Your ElevenLabs voice ID
  "character2": "abc456...",
  "narrator": "def789...",
  "voice_id": "={{ $node['Set Voice IDs'].json.voices[$json.character] }}"
}
```

---

### Node 4: Save Audio File

| Setting   | Value                     |
| --------- | ------------------------- |
| Node Type | **Code** (Binary to File) |

```javascript
const buffer = Buffer.from($input.first().json);
return {
  json: {
    episode_id: $input.first().json.episode_id,
    scene_number: $input.first().json.scene_number,
    character: $input.first().json.character,
  },
  binary: {
    data: {
      data: buffer,
      mimeType: "audio/mpeg",
      fileName: `scene_{{ $json.scene_number }}_{{ $json.character }}.mp3`,
    },
  },
};
```

---

### Node 5: Upload Audio to S3

| Setting   | Value                                                                         |
| --------- | ----------------------------------------------------------------------------- |
| Node Type | **AWS S3**                                                                    |
| Operation | **Upload**                                                                    |
| Bucket    | `cartoon-audio`                                                               |
| Key       | `episodes/{{ $json.episode_id }}/dialogue/scene_{{ $json.scene_number }}.mp3` |

---

### Node 6: Generate Background Music

| Setting   | Value                             |
| --------- | --------------------------------- |
| Node Type | **HTTP Request**                  |
| Method    | `POST`                            |
| URL       | `https://api.sun.com/v1/generate` |

**Or use Epidemic Sound API for pre-made tracks**

---

### Node 7: Mix Audio (FFmpeg)

| Setting   | Value               |
| --------- | ------------------- |
| Node Type | **Execute Command** |
| Command   | `ffmpeg`            |

```bash
ffmpeg -i dialogue.mp3 -i music.mp3 -filter_complex \
"[0:a]volume=1.0[dialogue];[1:a]volume=0.3,aloop=loop=-1:size=2e+09[music];\
[dialogue][music]amix=inputs=2:duration=first" \
episode_audio_mix.mp3
```

---

### Node 8: Store Audio Track

| Setting   | Value                                                 |
| --------- | ----------------------------------------------------- |
| Node Type | **AWS S3**                                            |
| Key       | `episodes/{{ $json.episode_id }}/audio/final_mix.mp3` |

---

## Complete Workflow 5 Diagram

```
┌──────────────┐      ┌──────────────┐      ┌──────────────┐
│   WEBHOOK    │ ───► │     CODE     │ ───► │    LOOP      │
│  /audio/     │      │  (Extract    │      │  (By         │
│   generate   │      │   Dialogue)  │      │   Character) │
└──────────────┘      └──────────────┘      └──────┬───────┘
                                                     │
                              ┌──────────────────────┴──────────────┐
                              │                                     │
                              ▼                                     ▼
                       ┌──────────────┐                     ┌──────────────┐
                       │   HTTP       │                     │   HTTP       │
                       │  (ElevenLabs │                     │  (Suno/      │
                       │   TTS)       │                     │   Epidemic)  │
                       └──────┬───────┘                     └──────┬───────┘
                              │                                     │
                              ▼                                     ▼
                       ┌──────────────┐                     ┌──────────────┐
                       │    CODE      │                     │   AWS S3     │
                       │ (Save as     │                     │  (Music)     │
                       │  Binary)     │                     └──────────────┘
                       └──────┬───────┘                               │
                              │                                       │
                              ▼                                       ▼
                       ┌──────────────┐                     ┌──────────────┐
                       │   AWS S3     │                     │   EXECUTE    │
                       │  (Dialogue)  │                     │  COMMAND     │
                       └──────────────┘                     │  (FFmpeg     │
                                                           │   Mix)       │
                                                           └──────┬───────┘
                                                                  │
                                                                  ▼
                                                           ┌──────────────┐
                                                           │   AWS S3     │
                                                           │ (Final Mix)  │
                                                           └──────────────┘
```

---

# WORKFLOW 6: Assembly & Editing

**Purpose**: Combine video clips, audio, and add effects

```
Webhook → Download Assets → Sync Clips → Add Transitions → Export
```

## Step-by-Step N8N Setup

### Node 1: Webhook Trigger

| Setting   | Value             |
| --------- | ----------------- |
| Node Type | **Webhook**       |
| Path      | `/assembly/start` |

---

### Node 2: Fetch All Scene Clips

| Setting   | Value        |
| --------- | ------------ |
| Node Type | **Postgres** |

```sql
SELECT scene_number, video_url, duration_seconds
FROM scenes
WHERE episode_id = {{ $json.episode_id }}
AND status = 'ready'
ORDER BY scene_number;
```

---

### Node 3: Download Clips Locally

| Setting   | Value               |
| --------- | ------------------- |
| Node Type | **Execute Command** |

```bash
# Download all clips to temp directory
mkdir -p /tmp/episode_{{ $json.episode_id }}/scenes
```

Then **Loop** through scenes:

| Node Type | **Execute Command**                                                                                             |
| --------- | --------------------------------------------------------------------------------------------------------------- |
| Command   | `wget -O /tmp/episode_{{ $json.episode_id }}/scenes/scene_{{ $json.scene_number }}.mp4 "{{ $json.video_url }}"` |

---

### Node 4: Generate FFmpeg Concat List

| Setting   | Value    |
| --------- | -------- |
| Node Type | **Code** |

```javascript
const scenes = $input.first().json;
let concatList = "";

scenes.forEach((scene) => {
  concatList += `file '/tmp/episode_${scene.episode_id}/scenes/scene_${scene.scene_number}.mp4'\n`;
  concatList += `duration ${scene.duration_seconds}\n`;
});

// Write to file
const fs = require("fs");
fs.writeFileSync(`/tmp/episode_${scenes[0].episode_id}/concat.txt`, concatList);

return {
  json: {
    episode_id: scenes[0].episode_id,
    concat_file: `/tmp/episode_${scenes[0].episode_id}/concat.txt`,
  },
};
```

---

### Node 5: Concatenate Videos

| Setting   | Value               |
| --------- | ------------------- |
| Node Type | **Execute Command** |

```bash
ffmpeg -f concat -safe 0 -i {{ $json.concat_file }} \
-c:v libx264 -preset medium -crf 23 \
-c:a aac -b:a 192k \
/tmp/episode_{{ $json.episode_id }}/raw_concat.mp4
```

---

### Node 6: Add Audio Track

| Setting   | Value               |
| --------- | ------------------- |
| Node Type | **Execute Command** |

```bash
ffmpeg -i /tmp/episode_{{ $json.episode_id }}/raw_concat.mp4 \
-i {{ $json.audio_url }} \
-c:v copy -c:a aac -map 0:v:0 -map 1:a:0 \
-shortest \
/tmp/episode_{{ $json.episode_id }}/with_audio.mp4
```

---

### Node 7: Add Intro

| Setting   | Value               |
| --------- | ------------------- |
| Node Type | **Execute Command** |

```bash
# Get intro from S3 or local template
ffmpeg -i {{ $env.INTRO_VIDEO_PATH }} \
-i /tmp/episode_{{ $json.episode_id }}/with_audio.mp4 \
-filter_complex "[0:v][1:v]concat=n=2:v=1[v];[0:a][1:a]concat=n=2:a=1[a]" \
-map "[v]" -map "[a]" \
/tmp/episode_{{ $json.episode_id }}/with_intro.mp4
```

---

### Node 8: Generate Subtitles

| Setting   | Value                                  |
| --------- | -------------------------------------- |
| Node Type | **HTTP Request**                       |
| URL       | `https://api.whisper.ai/v1/transcribe` |

**Or use local whisper**:

```bash
whisper /tmp/episode_{{ $json.episode_id }}/with_intro.mp4 \
--model medium \
--output_format srt \
--output_dir /tmp/episode_{{ $json.episode_id }}/
```

---

### Node 9: Burn Subtitles (Optional)

| Setting   | Value               |
| --------- | ------------------- |
| Node Type | **Execute Command** |

```bash
ffmpeg -i /tmp/episode_{{ $json.episode_id }}/with_intro.mp4 \
-vf "subtitles=/tmp/episode_{{ $json.episode_id }}/with_intro.srt:force_style='FontSize=24,PrimaryColour=&Hffffff&'" \
/tmp/episode_{{ $json.episode_id }}/with_subs.mp4
```

---

### Node 10: Export Final Video

| Setting   | Value               |
| --------- | ------------------- |
| Node Type | **Execute Command** |

```bash
# Final render with optimized settings
ffmpeg -i /tmp/episode_{{ $json.episode_id }}/with_subs.mp4 \
-c:v libx264 -preset slow -crf 20 \
-c:a aac -b:a 192k \
-movflags +faststart \
/tmp/episode_{{ $json.episode_id }}/final.mp4
```

---

### Node 11: Upload to S3

| Setting   | Value                                                                      |
| --------- | -------------------------------------------------------------------------- |
| Node Type | **AWS S3**                                                                 |
| Operation | **Upload**                                                                 |
| Bucket    | `cartoon-episodes`                                                         |
| Key       | `episodes/{{ $json.episode_id }}/final/episode_{{ $json.episode_id }}.mp4` |

---

## Complete Workflow 6 Diagram

```
┌──────────────┐      ┌──────────────┐      ┌──────────────┐
│   WEBHOOK    │ ───► │   POSTGRES   │ ───► │   EXECUTE    │
│ /assembly/   │      │  (Fetch      │      │   COMMAND    │
│    start     │      │   Scenes)    │      │  (mkdir)     │
└──────────────┘      └──────────────┘      └──────┬───────┘
                                                      │
                              ┌───────────────────────┴───────────────┐
                              │                                     │
                              ▼                                     ▼
                       ┌──────────────┐                     ┌──────────────┐
                       │     LOOP     │                     │    CODE      │
                       │ (Download    │                     │  (Generate   │
                       │  Clips)      │                     │   Concat)    │
                       └──────┬───────┘                     └──────┬───────┘
                              │                                     │
                              └────────────────────┬────────────────┘
                                                 │
                                                 ▼
                                      ┌──────────────┐      ┌──────────────┐
                                      │   EXECUTE    │ ───► │   EXECUTE    │
                                      │   COMMAND    │      │   COMMAND    │
                                      │  (Concat)    │      │  (Add Audio) │
                                      └──────┬───────┘      └──────┬───────┘
                                             │                     │
                                             ▼                     │
                                      ┌──────────────┐             │
                                      │   EXECUTE    │             │
                                      │   COMMAND    │             │
                                      │  (Add Intro) │             │
                                      └──────┬───────┘             │
                                             │                     │
                              ┌──────────────┼─────────────────────┘
                              │              │
                              ▼              ▼
                       ┌──────────────┐      ┌──────────────┐
                       │   HTTP       │      │   EXECUTE    │
                       │  (Whisper/   │      │   COMMAND    │
                       │   Subtitles) │      │  (Render)    │
                       └──────┬───────┘      └──────┬───────┘
                              │                     │
                              └──────────┬──────────┘
                                         │
                                         ▼
                                  ┌──────────────┐
                                  │   AWS S3     │
                                  │  (Upload     │
                                  │   Final)     │
                                  └──────────────┘
```

---

# WORKFLOW 7: QC & Publishing

**Purpose**: Quality check and publish to YouTube

```
Webhook → AI QC → Human Review (Optional) → YouTube Upload
```

## Step-by-Step N8N Setup

### Node 1: Webhook Trigger

| Setting   | Value            |
| --------- | ---------------- |
| Node Type | **Webhook**      |
| Path      | `/publish/start` |

---

### Node 2: AI Video QC

| Setting   | Value               |
| --------- | ------------------- |
| Node Type | **OpenAI** (Vision) |
| Model     | `gpt-4o`            |

**For full video, sample key frames**:

```javascript
// Extract frames
const scene = $input.first().json;
return {
  json: {
    episode_id: scene.episode_id,
    video_url: scene.video_url,
    frames_to_check: [0, 60, 120, 240, 360], // Sample at 0, 1min, 2min, etc.
  },
};
```

**Prompt**:

```
Review this cartoon episode for quality issues. Check:
1. Visual consistency throughout
2. Character continuity
3. Audio-video sync
4. Any glitches or artifacts
5. Overall quality score (1-10)

Respond with JSON:
{
  "pass": true/false,
  "score": 8.5,
  "issues": ["list any issues"],
  "recommendations": ["suggestions"]
}
```

---

### Node 3: Generate Metadata

| Setting   | Value      |
| --------- | ---------- |
| Node Type | **OpenAI** |
| Model     | `gpt-4o`   |

**Prompt**:

```
Generate YouTube metadata for this cartoon episode:

Title: {{ $json.title }}
Episode Number: {{ $json.episode_number }}
Summary: {{ $json.summary }}

Generate:
1. SEO-optimized title (60 chars max)
2. Description (5000 chars max, include timestamps)
3. Tags (comma-separated, relevant keywords)
4. Category

Output as JSON.
```

---

### Node 4: Generate Thumbnail

| Setting   | Value                                     |
| --------- | ----------------------------------------- |
| Node Type | **HTTP Request**                          |
| Service   | DALL-E 3, Midjourney, or Stable Diffusion |

**Prompt**:

```
YouTube thumbnail for cartoon episode:
{{ $json.title }}

Style: Eye-catching, colorful, 16:9 ratio, includes main character, exciting pose
```

---

### Node 5: Upload to YouTube

| Setting   | Value                                                                                                         |
| --------- | ------------------------------------------------------------------------------------------------------------- |
| Node Type | **HTTP Request**                                                                                              |
| Method    | `POST`                                                                                                        |
| URL       | `https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status,contentDetails` |

**Headers**:

```json
{
  "Authorization": "Bearer {{ $env.YOUTUBE_ACCESS_TOKEN }}",
  "Content-Type": "application/json"
}
```

**Body**:

```json
{
  "snippet": {
    "title": "{{ $json.metadata.title }}",
    "description": "{{ $json.metadata.description }}",
    "tags": {{ $json.metadata.tags }},
    "categoryId": "1"
  },
  "status": {
    "privacyStatus": "private",
    "selfDeclaredMadeForKids": false
  }
}
```

---

### Node 6: Upload Video

After getting upload URL from step 5:

| Setting   | Value                    |
| --------- | ------------------------ |
| Node Type | **HTTP Request**         |
| Method    | `PUT`                    |
| URL       | `{{ $json.upload_url }}` |
| Body      | Binary video data        |

---

### Node 7: Set Thumbnail

| Setting   | Value                                                                                      |
| --------- | ------------------------------------------------------------------------------------------ |
| Node Type | **HTTP Request**                                                                           |
| Method    | `POST`                                                                                     |
| URL       | `https://www.googleapis.com/upload/youtube/v3/thumbnails/set?videoId={{ $json.video_id }}` |

---

### Node 8: Schedule Publish

| Setting   | Value                                                                              |
| --------- | ---------------------------------------------------------------------------------- |
| Node Type | **HTTP Request**                                                                   |
| Method    | `PUT`                                                                              |
| URL       | `https://www.googleapis.com/youtube/v3/videos?part=status&id={{ $json.video_id }}` |

**Body**:

```json
{
  "id": "{{ $json.video_id }}",
  "status": {
    "privacyStatus": "scheduled",
    "publishAt": "2024-01-01T10:00:00Z"
  }
}
```

---

### Node 9: Update Episode Status

| Setting   | Value        |
| --------- | ------------ |
| Node Type | **Postgres** |

```sql
UPDATE episodes
SET
  status = 'published',
  youtube_id = '{{ $json.video_id }}',
  youtube_url = 'https://youtube.com/watch?v={{ $json.video_id }}',
  published_at = NOW()
WHERE id = {{ $json.episode_id }};
```

---

## Complete Workflow 7 Diagram

```
┌──────────────┐      ┌──────────────┐      ┌──────────────┐
│   WEBHOOK    │ ───► │   OPENAI     │ ───► │     IF       │
│  /publish/   │      │  (AI QC      │      │   (Pass?)    │
│    start     │      │   Vision)    │      │              │
└──────────────┘      └──────────────┘      └──────┬───────┘
                                                      │
                       ┌──────────────────────────────┴──────────┐
                       │ PASS                                  │ FAIL
                       ▼                                       │
              ┌──────────────┐                                 │
              │   OPENAI     │                                 │
              │  (Metadata   │                                 │
              │  Generator)  │                                 │
              └──────┬───────┘                                 │
                     │                                         │
                     ▼                                         │
              ┌──────────────┐                                 │
              │   HTTP       │                                 │
              │  (Thumbnail) │                                 │
              └──────┬───────┘                                 │
                     │                                         │
                     ▼                                         │
              ┌──────────────┐                                 │
              │   HTTP       │                                 │
              │  (YouTube    │                                 │
              │   Upload)    │                                 │
              └──────┬───────┘                                 │
                     │                                         │
                     ▼                                         │
              ┌──────────────┐                                 │
              │   HTTP       │                                 │
              │  (Schedule)  │                                 │
              └──────┬───────┘                                 │
                     │                                         │
                     ▼                                         ▼
              ┌──────────────┐                        ┌──────────────┐
              │   POSTGRES   │                        │   SLACK/     │
              │ (Update      │                        │   EMAIL      │
              │  Status)     │                        │  (Alert)     │
              └──────────────┘                        └──────────────┘
```

---

# WORKFLOW 8: Analytics & Optimization

**Purpose**: Track performance and optimize future episodes

```
Schedule → Fetch Analytics → Analyze Comments → Update Vector DB
```

## Step-by-Step N8N Setup

### Node 1: Schedule Trigger

| Setting   | Value                |
| --------- | -------------------- |
| Node Type | **Schedule Trigger** |
| Rule      | Every day at 9:00 AM |

---

### Node 2: Fetch Published Episodes

| Setting   | Value        |
| --------- | ------------ |
| Node Type | **Postgres** |

```sql
SELECT id, episode_number, youtube_id, published_at
FROM episodes
WHERE status = 'published'
AND published_at > NOW() - INTERVAL '30 days'
AND analytics_fetched = false;
```

---

### Node 3: Get YouTube Analytics

| Setting   | Value                                                |
| --------- | ---------------------------------------------------- |
| Node Type | **HTTP Request**                                     |
| Method    | `GET`                                                |
| URL       | `https://youtubeanalytics.googleapis.com/v2/reports` |

**Query Params**:

```
ids=channel==MINE
metrics=views,estimatedMinutesWatched,averageViewDuration,subscribersGained,likes,comments
dimensions=day
filters=video=={{ $json.youtube_id }}
startDate=30daysAgo
endDate=yesterday
```

---

### Node 4: Calculate Metrics

| Setting   | Value    |
| --------- | -------- |
| Node Type | **Code** |

```javascript
const analytics = $input.first().json;

const totalViews = analytics.rows.reduce((sum, row) => sum + row[0], 0);
const avgRetention =
  analytics.rows.reduce((sum, row) => sum + row[3], 0) / analytics.rows.length;

return {
  json: {
    episode_id: $input.first().json.id,
    youtube_id: $input.first().json.youtube_id,
    total_views: totalViews,
    avg_retention_rate: avgRetention,
    estimated_minutes_watched: analytics.rows[0][1],
    subscribers_gained: analytics.rows[0][3],
    likes: analytics.rows[0][4],
    comments_count: analytics.rows[0][5],
    fetched_at: new Date().toISOString(),
  },
};
```

---

### Node 5: Fetch Comments

| Setting   | Value                                                  |
| --------- | ------------------------------------------------------ |
| Node Type | **HTTP Request**                                       |
| Method    | `GET`                                                  |
| URL       | `https://www.googleapis.com/youtube/v3/commentThreads` |

**Query Params**:

```
part=snippet,replies
videoId={{ $json.youtube_id }}
maxResults=100
order=relevance
```

---

### Node 6: Analyze Comment Sentiment

| Setting   | Value      |
| --------- | ---------- |
| Node Type | **OpenAI** |

**Prompt**:

```
Analyze these YouTube comments for a cartoon video. Extract:
1. Overall sentiment (positive/negative/neutral)
2. Most mentioned character
3. Most enjoyed moments
4. Common complaints
5. Suggestions for improvement

Comments:
{{ $json.comments_text }}

Output as JSON.
```

---

### Node 7: Update Vector DB

| Setting   | Value                                  |
| --------- | -------------------------------------- |
| Node Type | **HTTP Request**                       |
| Method    | `POST`                                 |
| URL       | `https://your-pinecone-service/upsert` |

**Body**:

```json
{
  "vectors": [
    {
      "id": "episode_{{ $json.episode_number }}_analytics",
      "values": {{ $json.embedding }},
      "metadata": {
        "episode_number": {{ $json.episode_number }},
        "views": {{ $json.total_views }},
        "retention": {{ $json.avg_retention }},
        "sentiment": "{{ $json.sentiment }}",
        "top_character": "{{ $json.top_character }}"
      }
    }
  ]
}
```

---

### Node 8: Store Analytics

| Setting   | Value        |
| --------- | ------------ |
| Node Type | **Postgres** |

```sql
INSERT INTO episode_analytics (
  episode_id,
  total_views,
  avg_retention_rate,
  subscribers_gained,
  sentiment_score,
  top_character,
  fetched_at
) VALUES (
  {{ $json.episode_id }},
  {{ $json.total_views }},
  {{ $json.avg_retention_rate }},
  {{ $json.subscribers_gained }},
  {{ $json.sentiment_score }},
  '{{ $json.top_character }}',
  NOW()
)
ON CONFLICT (episode_id) DO UPDATE SET
  total_views = EXCLUDED.total_views,
  avg_retention_rate = EXCLUDED.avg_retention_rate,
  fetched_at = NOW();
```

---

## Complete Workflow 8 Diagram

```
┌──────────────┐      ┌──────────────┐      ┌──────────────┐
│  SCHEDULE    │ ───► │   POSTGRES   │ ───► │    LOOP      │
│  (Daily 9am) │      │  (Fetch      │      │  (By         │
│              │      │   Episodes)  │      │   Episode)   │
└──────────────┘      └──────────────┘      └──────┬───────┘
                                                      │
                              ┌───────────────────────┴──────────────┐
                              │                                     │
                              ▼                                     ▼
                       ┌──────────────┐                     ┌──────────────┐
                       │   HTTP       │                     │   HTTP       │
                       │  (YouTube    │                     │  (Comments)  │
                       │  Analytics)  │                     │              │
                       └──────┬───────┘                     └──────┬───────┘
                              │                                     │
                              ▼                                     │
                       ┌──────────────┐                             │
                       │    CODE      │                             │
                       │  (Calculate  │                             │
                       │   Metrics)   │                             │
                       └──────┬───────┘                             │
                              │                                     │
                              └──────────────────┬──────────────────┘
                                                 │
                                                 ▼
                                      ┌──────────────┐      ┌──────────────┐
                                      │   OPENAI     │ ───► │   HTTP       │
                                      │  (Sentiment  │      │  (Pinecone   │
                                      │  Analysis)   │      │   Upsert)    │
                                      └──────┬───────┘      └──────┬───────┘
                                             │                     │
                                             └──────────┬──────────┘
                                                        │
                                                        ▼
                                                 ┌──────────────┐
                                                 │   POSTGRES   │
                                                 │  (Store      │
                                                 │   Analytics) │
                                                 └──────────────┘
```

---

# Environment Variables Setup

Create these in your N8N environment:

```bash
# API Keys
OPENAI_API_KEY=sk-...
ELEVENLABS_API_KEY=...
RUNWAY_API_KEY=...
PINECONE_API_KEY=...
YOUTUBE_CLIENT_ID=...
YOUTUBE_CLIENT_SECRET=...
YOUTUBE_REFRESH_TOKEN=...

# Storage
AWS_ACCESS_KEY_ID=...
AWS_SECRET_ACCESS_KEY=...
S3_BUCKET_CARTOON_ASSETS=...
S3_BUCKET_EPISODES=...
S3_BUCKET_AUDIO=...

# Database
POSTGRES_HOST=localhost
POSTGRES_PORT=5432
POSTGRES_DB=cartoon_production
POSTGRES_USER=...
POSTGRES_PASSWORD=...

# N8N
N8N_WEBHOOK_URL=https://your-n8n.com
```

---

# Database Schema Reference

```sql
-- Episodes table
CREATE TABLE episodes (
  id SERIAL PRIMARY KEY,
  episode_number INTEGER UNIQUE,
  title TEXT,
  concept TEXT,
  season_arc TEXT,
  status TEXT DEFAULT 'concept_received',
  youtube_id TEXT,
  youtube_url TEXT,
  published_at TIMESTAMP,
  created_at TIMESTAMP DEFAULT NOW()
);

-- Scripts table
CREATE TABLE scripts (
  id SERIAL PRIMARY KEY,
  episode_id INTEGER REFERENCES episodes(id),
  script_data JSONB,
  total_scenes INTEGER,
  estimated_duration INTEGER,
  created_at TIMESTAMP DEFAULT NOW()
);

-- Scenes table
CREATE TABLE scenes (
  id SERIAL PRIMARY KEY,
  episode_id INTEGER REFERENCES episodes(id),
  scene_number INTEGER,
  setting TEXT,
  characters TEXT[],
  dialogue TEXT,
  visual_prompt TEXT,
  video_url TEXT,
  duration_seconds INTEGER,
  status TEXT DEFAULT 'pending',
  generated_at TIMESTAMP
);

-- Character assets
CREATE TABLE character_assets (
  id SERIAL PRIMARY KEY,
  character_name TEXT,
  expression TEXT,
  s3_key TEXT,
  status TEXT,
  created_at TIMESTAMP DEFAULT NOW(),
  UNIQUE(character_name, expression)
);

-- Analytics table
CREATE TABLE episode_analytics (
  id SERIAL PRIMARY KEY,
  episode_id INTEGER REFERENCES episodes(id),
  total_views BIGINT DEFAULT 0,
  avg_retention_rate DECIMAL,
  subscribers_gained INTEGER DEFAULT 0,
  sentiment_score DECIMAL,
  top_character TEXT,
  fetched_at TIMESTAMP DEFAULT NOW(),
  UNIQUE(episode_id)
);
```

---

# Quick Start Checklist

- [ ] Set up N8N instance (Docker or cloud)
- [ ] Configure all API credentials
- [ ] Set up PostgreSQL database
- [ ] Configure S3 buckets
- [ ] Create Workflow 1 (Concept & Input)
- [ ] Test Workflow 1 with manual trigger
- [ ] Create Workflow 2 (Story & Script)
- [ ] Test script generation
- [ ] Create Workflow 3 (Asset Generation)
- [ ] Set up ComfyUI/Stable Diffusion
- [ ] Create Workflow 4 (Animation)
- [ ] Test Runway/Pika APIs
- [ ] Create Workflow 5 (Audio)
- [ ] Configure ElevenLabs voices
- [ ] Create Workflow 6 (Assembly)
- [ ] Install FFmpeg on N8N server
- [ ] Create Workflow 7 (Publishing)
- [ ] Set up YouTube OAuth
- [ ] Create Workflow 8 (Analytics)
- [ ] Test full pipeline end-to-end

---

# Troubleshooting

## Common Issues

| Issue                       | Solution                                                           |
| --------------------------- | ------------------------------------------------------------------ |
| **Webhook not triggering**  | Check N8N is accessible from internet. Use ngrok for local testing |
| **API rate limits**         | Add Wait nodes between API calls. Use batch processing             |
| **Video processing fails**  | Ensure enough disk space. Check FFmpeg installation                |
| **Large workflow timeouts** | Split into smaller workflows. Use async processing                 |
| **S3 upload fails**         | Check bucket permissions. Verify file size limits                  |

## Debug Tips

1. **Use "Execute Workflow"** button to test individual nodes
2. **Pin data** to nodes for consistent re-testing
3. **Check N8N logs**: `docker logs n8n`
4. **Add "Set" nodes** before complex operations to verify data flow

---

Need help with a specific workflow? Each workflow above is designed to work independently and can be tested separately before connecting the full pipeline.
