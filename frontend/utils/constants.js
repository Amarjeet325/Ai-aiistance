export const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export const QUICK_ACTIONS = [
  {
    id: "book_meeting",
    title: "Book Meeting",
    icon: "Calendar",
    description: "Schedule a 30-min strategy session with our AI architects",
    badge: "Instant Call",
    color: "from-blue-600 to-indigo-600"
  },
  {
    id: "our_services",
    title: "Our Services",
    icon: "Briefcase",
    description: "Explore AI, Cloud, Next.js, and Blockchain solutions",
    badge: "Portfolio",
    color: "from-purple-600 to-pink-600"
  },
  {
    id: "career_opportunities",
    title: "Career Opportunities",
    icon: "Rocket",
    description: "Join Mobiloitte's elite engineering and AI division",
    badge: "We're Hiring",
    color: "from-emerald-600 to-teal-600"
  },
  {
    id: "talk_to_human",
    title: "Talk to Human",
    icon: "UserCheck",
    description: "Connect immediately with a live Senior Consultant",
    badge: "Live Support",
    color: "from-amber-600 to-orange-600"
  }
];

export const SUGGESTED_QUESTIONS = [
  "What enterprise RAG architecture does Mobiloitte recommend?",
  "How does the Fast Path optimization reduce embedding latency?",
  "Can you summarize the uploaded document for executive briefing?",
  "How is data secured and isolated across Pinecone namespaces?"
];

export const MAX_FILE_SIZE_BYTES = 50 * 1024 * 1024; // 50MB
export const ALLOWED_EXTENSIONS = [".pdf", ".docx", ".txt"];
export const ALLOWED_MIME_TYPES = [
  "application/pdf",
  "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
  "text/plain"
];
