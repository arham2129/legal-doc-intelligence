import { DocumentResponse, DocumentListResponse, AdminStatsResponse, CostSummaryResponse, QueryResponse } from "./api";

// ── Shared Mock State ──────────────────────────────────────────────────

export const MOCK_ADMIN_STATS: AdminStatsResponse = {
  total_documents: 1432,
  total_chunks: 18520,
  documents_processing: 3,
  documents_failed: 12,
  total_queries: 945,
  total_users: 14,
};

export const MOCK_COST_SUMMARY: CostSummaryResponse = {
  period: "all_time",
  ocr_cost_usd: 4.52,
  embedding_cost_usd: 12.45,
  generation_cost_usd: 142.30,
  total_cost_usd: 159.27,
  avg_cost_per_document_usd: 0.11,
  avg_cost_per_query_usd: 0.16,
  documents_processed: 1432,
  queries_served: 945,
};

const dateStr = (daysAgo: number) => {
  const d = new Date();
  d.setDate(d.getDate() - daysAgo);
  return d.toISOString();
};

export const MOCK_DOCUMENTS: DocumentResponse[] = [
  {
    id: "doc-1",
    title: "Master Services Agreement - TechCorp Inc.pdf",
    filename_original: "Master Services Agreement - TechCorp Inc.pdf",
    page_count: 34,
    status: "COMPLETED",
    error_message: null,
    file_size_bytes: 4500000,
    mime_type: "application/pdf",
    created_at: dateStr(1),
    updated_at: dateStr(1),
    chunk_count: 142,
  },
  {
    id: "doc-2",
    title: "Employment Agreement - John Doe (Signed).pdf",
    filename_original: "Employment Agreement - John Doe (Signed).pdf",
    page_count: 12,
    status: "COMPLETED",
    error_message: null,
    file_size_bytes: 1200000,
    mime_type: "application/pdf",
    created_at: dateStr(2),
    updated_at: dateStr(2),
    chunk_count: 45,
  },
  {
    id: "doc-3",
    title: "Series A Term Sheet v3_DRAFT.docx",
    filename_original: "Series A Term Sheet v3_DRAFT.docx",
    page_count: 8,
    status: "PROCESSING",
    error_message: null,
    file_size_bytes: 84000,
    mime_type: "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    created_at: dateStr(0),
    updated_at: dateStr(0),
    chunk_count: 0,
  },
  {
    id: "doc-4",
    title: "Global Privacy Policy 2024.pdf",
    filename_original: "Global Privacy Policy 2024.pdf",
    page_count: 18,
    status: "COMPLETED",
    error_message: null,
    file_size_bytes: 2100000,
    mime_type: "application/pdf",
    created_at: dateStr(5),
    updated_at: dateStr(5),
    chunk_count: 89,
  },
  {
    id: "doc-5",
    title: "Vendor Onboarding - Scanned.tiff",
    filename_original: "Vendor Onboarding - Scanned.tiff",
    page_count: 2,
    status: "FAILED",
    error_message: "OCR failed: Image resolution too low or corrupted file.",
    file_size_bytes: 5600000,
    mime_type: "image/tiff",
    created_at: dateStr(6),
    updated_at: dateStr(6),
    chunk_count: 0,
  },
  {
    id: "doc-6",
    title: "Intellectual Property Transfer Agreement.pdf",
    filename_original: "Intellectual Property Transfer Agreement.pdf",
    page_count: 24,
    status: "COMPLETED",
    error_message: null,
    file_size_bytes: 3100000,
    mime_type: "application/pdf",
    created_at: dateStr(8),
    updated_at: dateStr(8),
    chunk_count: 112,
  },
];

export const MOCK_CHUNKS: any[] = [
  {
    id: "chunk-1",
    text: "This Master Services Agreement ('Agreement') is entered into as of the Effective Date by and between TechCorp Inc. ('Provider') and the Client. Provider agrees to supply the software and consulting services described in the statements of work.",
    section_heading: "1. Preamble and Definitions",
    page_number: 1,
    page_numbers: [1],
    clause_reference: "1.1",
    token_count: 45,
    chunk_index: 0,
  },
  {
    id: "chunk-2",
    text: "Payment terms shall be Net 30 from the date of invoice. Late payments will incur an interest charge of 1.5% per month or the maximum permitted by law, whichever is less. All fees are exclusive of taxes.",
    section_heading: "4. Fees and Payment Terms",
    page_number: 4,
    page_numbers: [4],
    clause_reference: "4.2",
    token_count: 38,
    chunk_index: 18,
  },
  {
    id: "chunk-3",
    text: "Either party may terminate this Agreement for material breach if such breach remains uncured for a period of thirty (30) days following written notice specifying the breach in detail.",
    section_heading: "8. Term and Termination",
    page_number: 12,
    page_numbers: [12],
    clause_reference: "8.3",
    token_count: 32,
    chunk_index: 45,
  },
];

// ── Query Mock Data ──────────────────────────────────────────────────

export const MOCK_QUERY_RESPONSES: Record<string, QueryResponse> = {
  "What are the payment terms for TechCorp?": {
    query_id: "q_eval_payment",
    query_variants: ["TechCorp payment terms", "when to pay TechCorp"],
    answer: "Based on a comprehensive review of the TechCorp Master Services Agreement, the payment terms are strictly structured around a Net 30 schedule [Source 1]. Specifically, section 4.2 stipulates that all invoices must be paid within thirty (30) days from the date of issuance to avoid penalties. \n\nIn the event of non-compliance, the agreement mandates an interest charge on late payments capped at either 1.5% per month or the maximum statutory limit permitted by governing law, whichever is less [Source 1]. \n\nFurthermore, the preamble indicates that these conditions are binding upon both TechCorp Inc ('Provider') and the Client immediately upon the Effective Date [Source 2], and all stipulated fees exclude applicable local, state, or federal taxes [Source 1]. This ensures rigorous financial compliance and predictable cash flow for the vendor.",
    sources: [
      {
        index: 1,
        chunk_id: "chunk-2",
        document_id: "doc-1",
        document_title: "Master Services Agreement - TechCorp Inc.pdf",
        section_heading: "4. Fees and Payment Terms",
        page_numbers: [4],
        text_excerpt: "Payment terms shall be Net 30 from the date of invoice. Late payments will incur an interest charge of 1.5% per month or the maximum permitted by law, whichever is less. All fees are exclusive of taxes.",
        relevance_score: 0.94,
      },
      {
        index: 2,
        chunk_id: "chunk-1",
        document_id: "doc-1",
        document_title: "Master Services Agreement - TechCorp Inc.pdf",
        section_heading: "1. Preamble and Definitions",
        page_numbers: [1],
        text_excerpt: "This Master Services Agreement ('Agreement') is entered into as of the Effective Date by and between TechCorp Inc. ('Provider') and the Client. Provider agrees to supply the software and consulting services described in the statements of work.",
        relevance_score: 0.81,
      },
      {
        index: 3,
        chunk_id: "chunk-4",
        document_id: "doc-1",
        document_title: "Master Services Agreement - TechCorp Inc.pdf",
        section_heading: "4.3 Tax Liabilities",
        page_numbers: [5],
        text_excerpt: "Client shall be responsible for all sales, use, and excise taxes, and any other similar taxes, duties, and charges of any kind imposed by any federal, state, or local governmental entity on any amounts payable by Client hereunder.",
        relevance_score: 0.76,
      }
    ],
    timings: {
      total_ms: 1420,
      query_rewrite_ms: 180,
      faiss_search_ms: 22,
      bm25_search_ms: 28,
      rrf_merge_ms: 5,
      rerank_ms: 410,
      generation_ms: 775
    },
    cost: {
      total_usd: 0.0084,
      embedding_usd: 0.0003,
      generation_usd: 0.0081
    },
    cached: true
  },
  "Can the agreement be terminated if they don't pay?": {
    query_id: "q_eval_term",
    query_variants: ["terminate if not paid", "breach of contract termination"],
    answer: "Yes, the Master Services Agreement provides explicit mechanisms for termination in the event of non-payment. According to Section 8, non-payment is classified as a 'material breach' [Source 1]. \n\nHowever, the termination is not immediate. The agreement dictates a mandatory cure period: the terminating party must provide detailed written notice specifying the breach, and the non-breaching party is granted a thirty (30) day window to cure the outstanding balance [Source 1]. \n\nIf the payment remains unresolved after this 30-day period expires, the core termination clause is activated, allowing the Provider to formally dissolve the agreement and potentially seek damages for the uncured breach [Source 2].",
    sources: [
      {
        index: 1,
        chunk_id: "chunk-3",
        document_id: "doc-1",
        document_title: "Master Services Agreement - TechCorp Inc.pdf",
        section_heading: "8. Term and Termination",
        page_numbers: [12],
        text_excerpt: "Either party may terminate this Agreement for material breach if such breach remains uncured for a period of thirty (30) days following written notice specifying the breach in detail.",
        relevance_score: 0.95,
      },
      {
        index: 2,
        chunk_id: "chunk-3b",
        document_id: "doc-1",
        document_title: "Master Services Agreement - TechCorp Inc.pdf",
        section_heading: "8.4 Effect of Termination",
        page_numbers: [13],
        text_excerpt: "Upon termination of this Agreement for any reason, Client shall immediately pay Provider for all services rendered and expenses incurred prior to the effective date of termination. Provider reserves the right to pursue equitable relief.",
        relevance_score: 0.82,
      }
    ],
    timings: {
      total_ms: 1850,
      query_rewrite_ms: 210,
      faiss_search_ms: 32,
      bm25_search_ms: 45,
      rrf_merge_ms: 8,
      rerank_ms: 512,
      generation_ms: 1043
    },
    cost: {
      total_usd: 0.0125,
      embedding_usd: 0.0004,
      generation_usd: 0.0121
    },
    cached: false
  }
};

export const MOCK_QUERIES: any[] = [
  {
    query_id: "q_eval_1",
    original_query: "What are the payment terms for TechCorp?",
    query_variants: ["payment terms TechCorp", "how to pay TechCorp Net 30"],
    stages: {
      "Rewriting": "Used LLM to expand query",
      "Retrieval": "FAISS+BM25 returned 10 chunks",
      "Reranking": "CrossEncoder selected top 3",
      "Generation": "LLM generated 45 tokens"
    },
    timings: {
      total_ms: 1250,
      query_rewrite_ms: 300,
      faiss_search_ms: 15,
      bm25_search_ms: 22,
      rrf_merge_ms: 5,
      rerank_ms: 450,
      generation_ms: 458
    },
    cost: {
      total_usd: 0.0034,
      embedding_usd: 0.0001,
      generation_usd: 0.0033
    }
  },
  {
    query_id: "q_eval_2",
    original_query: "Can the agreement be terminated if they don't pay?",
    query_variants: ["termination clause unpaid invoices", "material breach non-payment"],
    stages: {
      "Rewriting": "Used LLM to expand query",
      "Retrieval": "FAISS+BM25 returned 10 chunks",
      "Reranking": "CrossEncoder selected top 3",
      "Generation": "LLM generated 80 tokens"
    },
    timings: {
      total_ms: 1850,
      query_rewrite_ms: 280,
      faiss_search_ms: 12,
      bm25_search_ms: 18,
      rrf_merge_ms: 3,
      rerank_ms: 520,
      generation_ms: 1017
    },
    cost: {
      total_usd: 0.0049,
      embedding_usd: 0.0001,
      generation_usd: 0.0048
    }
  }
];

export const MOCK_JOBS = [
  {
    document_id: "doc-3",
    title: "Series A Term Sheet v3_DRAFT.docx",
    status: "PROCESSING",
    chunks_created: 14,
    page_count: 8,
    updated_at: dateStr(0),
  },
  {
    document_id: "doc-5",
    title: "Vendor Onboarding - Scanned.tiff",
    status: "FAILED",
    chunks_created: 0,
    page_count: 2,
    updated_at: dateStr(6),
  },
  {
    document_id: "doc-2",
    title: "Employment Agreement - John Doe (Signed).pdf",
    status: "COMPLETED",
    chunks_created: 45,
    page_count: 12,
    updated_at: dateStr(2),
  },
  {
    document_id: "doc-1",
    title: "Master Services Agreement - TechCorp Inc.pdf",
    status: "COMPLETED",
    chunks_created: 142,
    page_count: 34,
    updated_at: dateStr(1),
  }
];

// Provide an easy checker hook
export function isDemoMode(): boolean {
  if (typeof window === "undefined") return false;
  return localStorage.getItem("LEGAL_RAG_DEMO") === "true";
}

// Router for mock interceptor
export function handleMockRoute(path: string, options?: RequestInit): any {
  if (path === "/admin/stats") return MOCK_ADMIN_STATS;
  if (path === "/admin/costs") return MOCK_COST_SUMMARY;
  if (path === "/admin/jobs") return { jobs: MOCK_JOBS };
  if (path === "/documents" || path === "/documents/") {
    return {
      documents: MOCK_DOCUMENTS,
      total: MOCK_DOCUMENTS.length
    };
  }
  if (path.startsWith("/documents/")) {
    const parts = path.split("/");
    const id = parts[2];
    
    if (parts[3] === "chunks") {
      return MOCK_CHUNKS;
    }
    
    // Document detail
    return MOCK_DOCUMENTS.find(d => d.id === id) || MOCK_DOCUMENTS[0];
  }
  
  if (path === "/admin/debug/queries") {
    return MOCK_QUERIES;
  }
  
  // Intercept query requests
  if (path === "/query" && options?.method === "POST" && options.body) {
    try {
      const body = JSON.parse(options.body as string);
      const question = body.question;
      // Return specific mock if exact match, otherwise a fallback default
      return MOCK_QUERY_RESPONSES[question] || {
        query_id: `q_generic_${Date.now()}`,
        query_variants: [question],
        answer: `(Generic Demo Answer) Based on the available demonstration documents, I found several references to "${question}". Please try one of the exact suggested questions for a fully-mocked deep dive.`,
        sources: [
          {
            index: 1,
            chunk_id: "chunk-generic",
            document_id: "doc-1",
            document_title: "Master Services Agreement - TechCorp Inc.pdf",
            section_heading: "General Reference",
            page_numbers: [1],
            text_excerpt: `Matches found broadly relating to the query: "${question}"`,
            relevance_score: 0.65,
          }
        ],
        timings: { total_ms: 600, query_rewrite_ms: 100, faiss_search_ms: 10, bm25_search_ms: 15, rrf_merge_ms: 4, rerank_ms: 120, generation_ms: 351 },
        cost: { total_usd: 0.0015, embedding_usd: 0.0001, generation_usd: 0.0014 },
        cached: false
      };
    } catch (e) {
      // Fallthrough
    }
  }
  
  return null; // fallthrough if not matched
}
