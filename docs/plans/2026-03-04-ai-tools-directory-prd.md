# AI Tools Directory SaaS - Product Requirements Document

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Build a comprehensive platform where users discover, submit, and review AI tools/models, featuring easy search, categorized listings, community submissions, and monetization via premium featured spots.

**Architecture:** Server-rendered React application using Next.js 14+ App Router, maximizing SEO and performance. Supabase serves as a Backend-as-a-Service (BaaS) handling PostgreSQL database, Row Level Security (RLS), and authentication (Email + Google). Deployment on Vercel for CI/CD and edge caching. Payment processing via Stripe.

**Tech Stack:** Next.js 14+, TypeScript, Tailwind CSS, shadcn/ui, Supabase (PostgreSQL + Auth), Stripe, Jest/React Testing Library, Vercel.

---

## 1. Product Vision & Goals

**Vision:** To become the go-to discovery engine for the rapidly expanding AI ecosystem, connecting creators of AI tools with businesses, developers, and enthusiasts seeking the right AI solutions.
**Core Value Proposition:** Intuitive search functionality, highly organized categorization, community-driven trust (reviews and upvotes), and a frictionless submission process for tool creators.
**Business Goal:** Achieve profitability through a freemium model where tool creators can list for free but pay for premium featured placement to drive traffic to their tools.

## 2. Target Users & Personas

- **The AI Enthusiast / Professional (Consumer):** Looking for tools to improve productivity, generate assets, or solve specific problems. Values fast search, clear pricing models, and trustworthy community reviews.
- **The Tool Creator (Supplier):** Developer or startup founder building AI tools. Values easy onboarding, visibility, tracking traffic generated from the directory, and cost-effective marketing (premium spots).
- **The Platform Admin (Moderator):** Ensures quality control. Values a fast, secure dashboard to review, approve, or reject community submissions and manage featured statuses.

## 3. Key Features

### MVP Scope (Weeks 1-4)
- User Authentication (Email & Password, Google OAuth via Supabase)
- Tool Submission Form (Name, description, category, website URL, tags, pricing model)
- Browse Interface (Grid/list view filtered by categories and tags)
- Search Bar (Basic text-based search across name, description, category)
- Tool Detail Page (Deep link to a specific tool, showing all metadata, upvotes, and reviews)
- Admin Moderation Dashboard (Approve/Reject pending tool submissions)
- Basic SEO (Dynamic meta tags, Server-Side Rendering, sitemap.xml)
- Monetization (Stripe Checkout for "Get Featured" premium spots)

### Nice-to-Have (Post-MVP)
- AI-Powered Semantic/RAG Search for natural language queries (e.g., "tools to animate line drawings")
- User Collections (Bookmarks/Save for later)
- Creator Analytics Dashboard (Visits, clicks, upvote trends)

## 4. User Stories & Flows

**Consumer Flow:**
1. Lands on Homepage -> Sees featured tools and top categories.
2. Uses search bar to find "video generators".
3. Clicks a tool -> Views Tool Detail Page, reads reviews, creates account to upvote.
4. Clicks "Visit Website" to go to the tool's actual site.

**Creator Flow:**
1. Clicks "Submit Tool" -> Prompted to log in/sign up.
2. Fills out multi-step form (Details, Media, Pricing).
3. Submits tool -> Placed in "Pending" status.
4. Optionally presented with "Skip the queue & Get Featured" upsell (Stripe checkout).
5. Receives email when admin approves the tool.

**Admin Flow:**
1. Logs into admin route (protected by Supabase RLS).
2. Views list of pending submissions.
3. Reviews data, fixes typos, clicks "Approve". Tool goes live instantly.

## 5. Database Schema (Supabase PostgreSQL)

**`profiles`**
- `id` (uuid, references auth.users)
- `full_name` (text)
- `avatar_url` (text)
- `role` (enum: USER, ADMIN)

**`categories`**
- `id` (uuid)
- `name` (text, e.g., "Video Editing")
- `slug` (text, unique)

**`tools`** (Handles both approved tools and submissions based on status)
- `id` (uuid)
- `name` (text)
- `slug` (text, unique)
- `description` (text)
- `website_url` (text)
- `category_id` (uuid, references categories.id)
- `pricing_model` (enum: FREE, FREEMIUM, PAID, OPEN_SOURCE)
- `submitter_id` (uuid, references profiles.id)
- `status` (enum: PENDING, APPROVED, REJECTED)
- `is_featured` (boolean, default false)
- `featured_until` (timestampz, nullable)
- `upvotes_count` (integer, default 0)
- `created_at` (timestampz)

**`tags`**
- `id` (uuid)
- `name` (text)
- `slug` (text, unique)

**`tool_tags`**
- `tool_id` (uuid)
- `tag_id` (uuid)

**`upvotes`**
- `tool_id` (uuid)
- `user_id` (uuid)
- *Composite Primary Key (tool_id, user_id)*

**`reviews`**
- `id` (uuid)
- `tool_id` (uuid)
- `user_id` (uuid)
- `rating` (smallint, 1-5)
- `comment` (text)
- `created_at` (timestampz)

## 6. Non-Functional Requirements, Risks & Assumptions
*(Incorporated via Brainstorming Skill Constraints)*

**Non-Functional Requirements:**
- **Performance:** Homepage and Tool Detail pages must have Lighthouse SEO & Performance scores > 90 to ensure search ranking. LCP < 2.5s.
- **Scale:** Initial architecture must support 10k monthly visitors and 1,000 tool records cleanly.
- **Security:** RLS (Row Level Security) strictly applied. Only Admins can modify tool statuses. Users can only edit their own submissions.

**Explicit Non-Goals for MVP:**
- Implementing internal payment distribution (all payments go to site owner).
- Complex multi-step wizard for submission (keep it to a single long-form layout for speed).
- Automated AI scraping for tool details (creators must input data manually).

**Assumptions:**
- Tool creators are willing to pay upfront for featured space without historical traffic data.
- The platform will self-seed initially (we will manually upload the first 50-100 tools to overcome the cold start problem).
- Next.js default caching semantics are sufficient for read-heavy operations.

## 7. Success Metrics
- **Acquisition:** > 50 organic tools submitted in Month 1.
- **Engagement:** > 10% of signed-in users perform an upvote or review.
- **Monetization:** > 2% conversion rate of submitted tools upgrading to featured status.

---

## 8. Next Steps / Roadmap (First Sprint: Core Foundation)

The following checklist adheres to the `@writing-plans` atomic structure and TDD methodology.

### Task 1: Initialize Next.js Project & UI Setup

**Files:**
- Create: `tailwind.config.ts`, `components.json` (shadcn config)
- Modify: `app/layout.tsx`, `app/page.tsx`
- Test: `__tests__/Home.test.tsx`

**Step 1: Write the failing test**
```tsx
// __tests__/Home.test.tsx
import { render, screen } from '@testing-library/react'
import Home from '@/app/page'

describe('Home Page', () => {
  it('renders the main heading', () => {
    render(<Home />)
    expect(screen.getByText(/AI Tools Directory/i)).toBeInTheDocument()
  })
})
```

**Step 2: Run test to verify it fails**
Run: `npm test`
Expected: FAIL.

**Step 3: Write minimal implementation**
```tsx
// app/page.tsx
export default function Home() {
  return (
    <main className="container mx-auto p-4">
      <h1 className="text-4xl font-bold">AI Tools Directory</h1>
      <p>Discover the best AI tools.</p>
    </main>
  )
}
```

**Step 4: Run test to verify it passes**
Run: `npm test`
Expected: PASS.

**Step 5: Commit**
```bash
git add .
git commit -m "feat: initialize Next.js app with basic homepage and testing setup"
```

### Task 2: Supabase Client Setup

**Files:**
- Create: `utils/supabase/client.ts`, `utils/supabase/server.ts`
- Modify: `.env.local`
- Test: `__tests__/supabase.test.ts`

**Step 1: Write the failing test**
```typescript
// __tests__/supabase.test.ts
import { createClient } from '@/utils/supabase/client'

describe('Supabase Client', () => {
  it('initializes without throwing', () => {
    expect(() => createClient()).not.toThrow()
  })
})
```

**Step 2: Run test to verify it fails**
Run: `npm test`
Expected: FAIL (module not found).

**Step 3: Write minimal implementation**
```typescript
// utils/supabase/client.ts
import { createBrowserClient } from '@supabase/ssr'

export const createClient = () =>
  createBrowserClient(
    process.env.NEXT_PUBLIC_SUPABASE_URL!,
    process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY!
  )
```

**Step 4: Run test to verify it passes**
Run: `npm test`
Expected: PASS.

**Step 5: Commit**
```bash
git add utils/supabase/client.ts __tests__/supabase.test.ts
git commit -m "feat: setup Supabase browser client"
```

### Task 3: Database Schema Migration Script

**Files:**
- Create: `supabase/migrations/00001_initial_schema.sql`
- Modify: None
- Test: Manual Supabase local initialization test

**Step 1: Write the failing test**
N/A (Database migration relies on Supabase CLI verification).
Run: `supabase start`
Expected: No tables exist yet.

**Step 2: Write minimal implementation**
Create the migration file containing the tables detailed in Section 5 (profiles, categories, tools). Include RLS policies allowing public read access, but restricting inserts/updates to authenticated users.

**Step 3: Commit**
```bash
git add supabase/migrations/
git commit -m "db: create initial schema for users, tools, categories"
```

### Task 4: Global Navbar & Authentication State

**Files:**
- Create: `components/navigation/Navbar.tsx`
- Modify: `app/layout.tsx`
- Test: `__tests__/Navbar.test.tsx`

**Step 1: Write the failing test**
```tsx
// __tests__/Navbar.test.tsx
import { render, screen } from '@testing-library/react'
import { Navbar } from '@/components/navigation/Navbar'

describe('Navbar', () => {
  it('renders logo and login button', () => {
    render(<Navbar />)
    expect(screen.getByText(/AI Tools/i)).toBeInTheDocument()
    expect(screen.getByRole('button', { name: /login/i })).toBeInTheDocument()
  })
})
```

**Step 2: Run test to verify it fails**
Run: `npm test`
Expected: FAIL.

**Step 3: Write minimal implementation**
```tsx
// components/navigation/Navbar.tsx
import Link from 'next/link'

export function Navbar() {
  return (
    <nav className="flex justify-between items-center p-4 border-b">
      <Link href="/" className="font-bold text-xl">AI Tools</Link>
      <button className="px-4 py-2 bg-blue-500 text-white rounded">Login</button>
    </nav>
  )
}
```

**Step 4: Run test to verify it passes**
Run: `npm test`
Expected: PASS.

**Step 5: Commit**
```bash
git add components/navigation/Navbar.tsx __tests__/Navbar.test.tsx
git commit -m "feat: add global Navbar component"
```
