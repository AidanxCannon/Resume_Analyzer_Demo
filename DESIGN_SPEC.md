# Resume Generation Rebuild Design Spec

## Objective
Reimagine the resume generation pipeline as a multi-stage system that behaves like a seasoned resume coach: structured, tone-aware, visually calibrated, and ATS-friendly. The goal is to replace the ad-hoc prompt approach with a defined flow where each stage enriches the next, leading to more consistent, human-quality outputs.

## High-Level Pipeline
1. **Resume Understanding** – Parse the uploaded resume (text, Markdown, PDF) into a normalized JSON schema that captures contact info, summary, experience entries, education, skills, certifications, projects/awards, and inferred tone/context. Detect missing sections, identify the candidate level, and record raw bullets for later rewriting.
2. **Job Context Analysis** – Parse the requested job title and description to extract job level, domain (tech, corporate, hospitality, creative, etc.), emphasis (hard vs. soft skills), keywords, and tone cues. Record semantic matches between resume items and job requirements.
3. **Resume Generation Logic** – Use the structured resume + job context to:
   - Generate a tailored Professional Summary (2–3 sentences) referencing core experience, job focus, and measurable language.
   - Map skills to dynamic clusters (Technical, Tools, Soft Skills) ordered by relevance.
   - Rewrite experience bullets with Action + Task + Result structure, applying style rules per domain (e.g., metrics for tech, warmth for hospitality, expressive voice for creative).
   - Format education/certifications with consistent styling, optionally surfacing coursework for early-career profiles.
   - Include optional Projects/Awards/Volunteer sections only if data exists.
4. **Template & Tone Modeling** – Support multiple template styles (Modern, Minimalist, Creative, Executive) that control section order, header treatment, accent styling, bullet spacing, and tone intensity. Each template provides formatting metadata (fonts, spacing) that the generator uses to describe expected output.
5. **Human Editing Layer** – After the first draft, apply a refinement pass to:
   - Smooth sentences and eliminate redundant phrases.
   - Ensure tense consistency (past for past roles, present for current).
   - Validate spacing/indentation and remove filler language.
6. **Export Formatting** – Produce Markdown for UI preview and metadata for DOCX/PDF exports. Ensure outputs are ATS-ready (no tables or non-standard symbols) while still feeling premium.

## Data Models
### Parsed Resume Schema
```json
{
  "name": "",
  "contact": { "email": "", "phone": "", "linkedin": "", "location": "" },
  "summary": "",
  "experience": [
    { "title": "", "company": "", "dates": "", "location": "", "bullets": [] }
  ],
  "education": [],
  "skills": [],
  "certifications": [],
  "projects": [],
  "awards": [],
  "volunteer": [],
  "tone": "",
  "level": ""
}
```

### Job Context Schema
- `job_title`, `job_level`, `domain`, `tone`, `keywords`, `emphasis`, `context_notes`

## Template Metadata
Each template (Modern, Minimalist, Creative, Executive) should define:
- Layout order (primary sections + optional sections)
- Header style (filtered contact line, divider, uppercase name)
- Tone filters (e.g., tech template favors concise metrics, creative template allows expressive verbs)
- Visual cues (accent color, spacing hints, bullet symbol)
- Delivery hints (Goal: ATS friendly, no tables)

## Stage Responsibilities
### Stage 1: Resume Understanding
- Extract structured sections using regex/parsing on Markdown or plaintext.
- Detect candidate tone by scanning adjectives/verbs and presence of metrics.
- Identify missing sections (e.g., no summary, few skills) to signal later prompts.

### Stage 2: Job Context Analysis
- Use keyword extraction/semantic matching (e.g., fuzzy search) to map job description to domain and level.
- Determine emphasis (hard vs. soft skills) based on keywords density.
- Produce prioritized keyword list for inclusion.

### Stage 3: Resume Generation Logic
- Summary: Combine resume highlights with job focus; avoid generic phrases.
- Skills: Deduplicate, assign to categories, prioritize by job relevance, and order for readability.
- Experience: For each role, rephrase bullets with Action + Task + Result while honoring facts. Include metrics only when present in source.
- Education/Certifications: Format with consistent structure and add coursework for entry-level if provided.
- Optional Sections: Include Projects/Awards/Volunteer only when original resume contains them; summarize naturally.

### Stage 4: Template & Tone Modeling
- Map `style` input to template metadata.
- Adjust tone descriptors and instruct the generator to use template-specific guidance.

### Stage 5: Human Editing Layer
- Run a “polish” pass that shortens sentences, ensures verb tense consistency, balances tone, and verifies section spacing.
- Possibly leverage a simple heuristic (sentence length, repeated phrases) or a second prompt call dedicated to editing.

### Stage 6: Export Formatting
- Output Markdown and metadata JSON for downloads.
- Provide structured metadata (`style`, `tone`, `job_alignment`, `keywords_used`, `sections`) to downstream components.
- Ensure Markdown renders cleanly with proper spacing between bullets (two spaces at line ends if necessary).

## Implementation Plan
1. Create parser utilities to transform the existing resume text into the new schema and detect tone/context.
2. Build a job context analyzer to populate job metadata used for tone modeling and keyword prioritization.
3. Refactor `services.resume_generation` to drive the new pipeline:
   - Generate structured inputs (resume + job context).
   - Compose the prompt using template metadata and stage outputs.
   - Provide dedicated polishing guidance after generation.
4. Update response handling to return both Markdown and metadata.
5. Add tests or sample fixtures to validate each stage.

## Next Steps
1. Implement the resume parser and job context analyzer stubs.
2. Extend the prompt builder to consume the new metadata and emphasize the human editing stage.
3. Confirm the existing endpoints handle the new metadata (e.g., include in exports).
