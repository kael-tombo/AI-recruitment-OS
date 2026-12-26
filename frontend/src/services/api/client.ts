/**
 * AI Recruitment OS — Typed API Client
 * Covers all 201 backend endpoints across 25+ microservices.
 *
 * Conventions:
 *   listX   — GET with list
 *   getX    — GET single
 *   createX — POST
 *   updateX — PUT/PATCH
 *   deleteX — DELETE
 *   searchX — GET/POST with query
 *   XMe     — current user resource
 *   XByY    — filtered/related resource
 */
import type {
  AuthTypes,
  SsoTypes,
  MailingTypes,
  TenantTypes,
  UserTypes,
  ApplicationTypes,
  CandidateTypes,
  ResumeTypes,
  GuideTypes,
  LetterTypes,
  TranscriptTypes,
  ShareTypes,
  JobTypes,
  InterviewTypes,
  PpeTypes,
  AiTypes,
  AiEvaluationTypes,
  AssessmentTypes,
  AnalyticsTypes,
  WorkflowTypes,
  NotificationTypes,
  ComplianceTypes,
  BillingTypes,
  SearchTypes,
  WebSocketTypes,
  ResumeAnalysisTypes,
  SchedulingTypes,
  FraudTypes,
  ComplianceAutomationTypes,
  TalentIntelTypes,
  WorkflowAutomationTypes,
  VideoRoomTypes,
  InnovationsTypes,
  ActivityTypes,
  HealthResponse,
  ListResponse,
  PaginatedResponse,
  MessageResponse,
  TagTypes,
  OfferTypes,
  ReviewTypes,
  ReferralTypes,
} from './types';

const API_BASE = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

const getCsrfToken = (): string | null => {
  if (typeof document === 'undefined') return null;
  const match = document.cookie.match(/csrf_token=([^;]+)/);
  return match ? match[1] : null;
};

type UnauthorizedHandler = () => void;
const unauthorizedHandlers: Set<UnauthorizedHandler> = new Set();

export function onUnauthorized(handler: UnauthorizedHandler) {
  unauthorizedHandlers.add(handler);
  return () => unauthorizedHandlers.delete(handler);
}

/** A message left on the public contact page. Only an AIROS operator can read it. */
export type ContactMessage = {
  id: string;
  name: string;
  email: string;
  organization: string | null;
  intent: ContactIntent;
  message: string;
  created_at: string;
};

const TIME_WITHOUT_ZONE = /^\d{4}-\d\d-\d\dT\d\d:\d\d(:\d\d(\.\d+)?)?$/;

/** The API sends UTC times without a zone. A browser would read them as local time. */
const markUtc = (_key: string, value: unknown) =>
  typeof value === 'string' && TIME_WITHOUT_ZONE.test(value) ? `${value}Z` : value;

const TOKEN = 'airos_token';
const REFRESH_TOKEN = 'airos_refresh_token';

class APIClient {
  private token: string | null = null;
  private renewal: Promise<boolean> | null = null;

  /** Null signs out. The refresh token keeps a person signed in after the access token expires. */
  setToken(token: string | null, refreshToken?: string | null) {
    this.token = token;
    if (token) localStorage.setItem(TOKEN, token);
    else localStorage.removeItem(TOKEN);
    if (token && refreshToken) localStorage.setItem(REFRESH_TOKEN, refreshToken);
    else if (!token) localStorage.removeItem(REFRESH_TOKEN);
  }

  /**
   * Replaces an access token the API refused. False means the session is over.
   * A refresh token works once, so requests and tabs take turns and reuse the result.
   */
  private renew(refused: string): Promise<boolean> {
    const run = async () => {
      const current = localStorage.getItem(TOKEN);
      if (current && current !== refused) {
        this.token = current;
        return true;
      }
      const refreshToken = localStorage.getItem(REFRESH_TOKEN);
      if (!refreshToken) return false;
      let response: Response;
      try {
        response = await fetch(`${API_BASE}/api/v1/auth/refresh`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ refresh_token: refreshToken }),
          signal: AbortSignal.timeout(30_000),
        });
      } catch {
        throw new APIError('Network error', 0);
      }
      if (response.status === 401) return false;
      if (!response.ok) throw new APIError(`API error: ${response.status}`, response.status);
      const data = (await response.json()) as AuthTypes.RefreshResponse;
      this.setToken(data.access_token, data.refresh_token);
      return true;
    };
    // Web Locks exist on https and localhost only.
    const inTurn = async (): Promise<boolean> => (navigator.locks ? await navigator.locks.request('airos-session', run) : run());
    const renewal = (this.renewal ??= inTurn().finally(() => {
      this.renewal = null;
    }));
    return renewal;
  }

  private endSession() {
    this.setToken(null);
    unauthorizedHandlers.forEach((h) => {
      try {
        h();
      } catch {
        /* noop */
      }
    });
  }

  getToken(): string | null {
    if (!this.token) this.token = typeof window !== 'undefined' ? localStorage.getItem('airos_token') : null;
    return this.token;
  }

  private async request<T>(
    endpoint: string,
    options: RequestInit & { params?: Record<string, string> } = {},
    renewed = false,
  ): Promise<T> {
    const { params, ...fetchOptions } = options;
    let url = `${API_BASE}/api/v1${endpoint}`;
    if (params) url += `?${new URLSearchParams(params).toString()}`;
    // The browser sets the multipart boundary itself.
    const isForm = typeof FormData !== 'undefined' && fetchOptions.body instanceof FormData;
    const headers: Record<string, string> = {
      ...(isForm ? {} : { 'Content-Type': 'application/json' }),
      ...(fetchOptions.headers as Record<string, string>),
    };
    const token = this.getToken();
    if (token) headers['Authorization'] = `Bearer ${token}`;

    const method = (fetchOptions.method || 'GET').toUpperCase();
    if (['POST', 'PUT', 'DELETE', 'PATCH'].includes(method)) {
      const csrfToken = getCsrfToken();
      if (csrfToken) headers['X-CSRF-Token'] = csrfToken;
    }

    const controller = new AbortController();
    const timeout = setTimeout(() => controller.abort(), 30_000);
    let response: Response;
    try {
      response = await fetch(url, { ...fetchOptions, headers, signal: controller.signal });
    } catch (e) {
      clearTimeout(timeout);
      if (e instanceof DOMException && e.name === 'AbortError') {
        throw new APIError('Request timed out', 0);
      }
      throw new APIError('Network error', 0);
    }
    clearTimeout(timeout);

    if (response.status === 401 && token && !renewed && (await this.renew(token))) {
      return this.request<T>(endpoint, options, true);
    }
    // Refused with a token made a moment ago: this answer is about the request
    // (a wrong current password, say), not about the session.
    if (response.status === 401 && !renewed) {
      this.endSession();
      let detail = '';
      try {
        detail = (await response.json())?.detail || '';
      } catch {
        /* noop */
      }
      throw new APIError(detail || 'Unauthorized', 401);
    }

    if (!response.ok) {
      let detail: unknown = '';
      let code: string | undefined;
      let capability: string | undefined;
      try {
        const body = await response.json();
        detail = body?.detail ?? body?.message ?? '';
        if (Array.isArray(detail)) detail = detail.map((d) => d?.msg ?? '').join('; ');
        if (detail && typeof detail === 'object') {
          const structured = detail as { code?: string; capability?: string; message?: string };
          code = structured.code;
          capability = structured.capability;
          detail = structured.message || '';
        }
      } catch {
        /* noop */
      }
      // Every screen would fail the same way. The sign-in page says why.
      if (code === 'workspace_suspended' && token) this.endSession();
      const fallback = response.status === 429 ? 'Too many requests. Wait a minute, then try again.' : `API error: ${response.status}`;
      const message = typeof detail === 'string' && detail ? detail : fallback;
      throw new APIError(message, response.status, code, capability);
    }

    if (response.status === 204) return undefined as T;
    return JSON.parse(await response.text(), markUtc);
  }

  // ========================================================================
  // GLOBAL HEALTH
  // ========================================================================

  async health() {
    try {
      const res = await fetch(`${API_BASE}/health`, {
        signal: AbortSignal.timeout(5_000),
      });
      return (await res.json()) as { status: string; service?: string; version?: string };
    } catch {
      return { status: 'unknown' } as { status: string };
    }
  }

  // ========================================================================
  // AUTH SERVICE
  // ========================================================================

  auth = {
    health: () => this.request<HealthResponse>('/auth/health'),
    register: (data: AuthTypes.RegisterRequest) =>
      this.request<AuthTypes.RegisterResponse>('/auth/register', {
        method: 'POST',
        body: JSON.stringify(data),
      }),
    login: async (email: string, password: string) => {
      const data = await this.request<AuthTypes.LoginResponse | AuthTypes.PendingLogin>('/auth/login', {
        method: 'POST',
        body: JSON.stringify({ email, password }),
      });
      if ('access_token' in data) this.setToken(data.access_token, data.refresh_token);
      return data;
    },
    /** Six digits are an authenticator code; anything else is a backup code. */
    loginWithCode: async (pendingToken: string, code: string) => {
      const data = await this.request<AuthTypes.LoginResponse>('/auth/login/2fa', {
        method: 'POST',
        body: JSON.stringify({ pending_token: pendingToken, code, use_backup_code: !/^\d{6}$/.test(code) }),
      });
      this.setToken(data.access_token, data.refresh_token);
      return data;
    },
    refresh: (data: AuthTypes.RefreshRequest) =>
      this.request<AuthTypes.RefreshResponse>('/auth/refresh', {
        method: 'POST',
        body: JSON.stringify(data),
      }),
    logout: async () => {
      try {
        const refreshToken = localStorage.getItem(REFRESH_TOKEN);
        await this.request<AuthTypes.LogoutResponse>('/auth/logout', {
          method: 'POST',
          ...(refreshToken ? { body: JSON.stringify({ refresh_token: refreshToken }) } : {}),
        });
      } finally {
        // Signing out must work here even when the server cannot be reached.
        this.setToken(null);
      }
    },
    verifyEmail: (data: AuthTypes.VerifyEmailRequest) =>
      this.request<MessageResponse>('/auth/verify-email', { method: 'POST', body: JSON.stringify(data) }),
    resendVerification: (data: AuthTypes.ResendVerificationRequest) =>
      this.request<MessageResponse>('/auth/resend-verification', {
        method: 'POST',
        body: JSON.stringify(data),
      }),
    forgotPassword: (data: AuthTypes.ForgotPasswordRequest) =>
      this.request<AuthTypes.ForgotPasswordResponse>('/auth/forgot-password', {
        method: 'POST',
        body: JSON.stringify(data),
      }),
    resetPassword: (data: AuthTypes.ResetPasswordRequest) =>
      this.request<AuthTypes.ResetPasswordResponse>('/auth/reset-password', {
        method: 'POST',
        body: JSON.stringify(data),
      }),
    deactivate: (data?: AuthTypes.DeactivateRequest) =>
      this.request<MessageResponse>('/auth/deactivate', {
        method: 'POST',
        body: JSON.stringify(data || {}),
      }),
    reactivate: () =>
      this.request<MessageResponse>('/auth/reactivate', { method: 'POST' }),
    changePassword: (data: AuthTypes.ChangePasswordRequest) =>
      this.request<MessageResponse>('/auth/change-password', {
        method: 'POST',
        body: JSON.stringify(data),
      }),
    getMe: () => this.request<AuthTypes.MeResponse>('/auth/me'),
    /** Candidates only: an employer's workspace manages the accounts of its staff. */
    exportMyData: () => this.request<Record<string, unknown>>('/auth/me/export'),
    eraseMyAccount: (password: string) =>
      this.request<MessageResponse>('/auth/me/erase', { method: 'POST', body: JSON.stringify({ password }) }),
    updateMyProfile: (data: AuthTypes.ProfileUpdateRequest) =>
      this.request<AuthTypes.MeResponse>('/auth/me', {
        method: 'PUT',
        body: JSON.stringify(data),
      }),
    /** @deprecated Sign-in never checks these. Use `twoFactor`. */
    enableMfa: (data: AuthTypes.MFAEnableRequest) =>
      this.request<AuthTypes.MFAEnableResponse>('/auth/mfa/enable', { method: 'POST', body: JSON.stringify(data) }),
    /** @deprecated Sign-in never checks these. Use `twoFactor`. */
    verifyMfa: (data: AuthTypes.MFAVerifyRequest) =>
      this.request<AuthTypes.MFAVerifyResponse>('/auth/mfa/verify', { method: 'POST', body: JSON.stringify(data) }),
    /** The codes that sign-in asks for. */
    twoFactor: {
      status: () => this.request<{ enabled: boolean; backup_codes_remaining: number }>('/auth/2fa/status'),
      setup: () => this.request<{ secret: string; qr_code_data_url: string }>('/auth/2fa/setup', { method: 'POST' }),
      enable: (code: string) =>
        this.request<{ backup_codes: string[] }>('/auth/2fa/enable', { method: 'POST', body: JSON.stringify({ code }) }),
      disable: (password: string) =>
        this.request<{ enabled: boolean }>('/auth/2fa/disable', { method: 'POST', body: JSON.stringify({ password }) }),
    },
    listApiKeys: () => this.request<AuthTypes.APIKey[]>('/auth/api-keys'),
    createApiKey: (data: AuthTypes.APIKeyCreateRequest) =>
      this.request<AuthTypes.APIKey>('/auth/api-keys', { method: 'POST', body: JSON.stringify(data) }),
    revokeApiKey: (keyId: string) =>
      this.request<MessageResponse>(`/auth/api-keys/${keyId}`, { method: 'DELETE' }),
    ssoLogin: (provider: string, code: string, redirectUri: string) =>
      this.request<AuthTypes.SSOLoginResponse>(`/auth/sso/${provider}`, {
        method: 'POST',
        body: JSON.stringify({ code, redirect_uri: redirectUri }),
      }),
    adminSeedDemo: () =>
      this.request<MessageResponse>('/auth/admin/seed-demo', { method: 'POST' }),
  };

  // ========================================================================
  // SSO SERVICE
  // ========================================================================

  sso = {
    health: () => this.request<HealthResponse>('/sso/health'),
    listProviders: () => this.request<SsoTypes.SsoProviderList>('/sso/providers'),
    getAuthorizeUrl: (provider: string, redirectUri: string) =>
      this.request<SsoTypes.SsoAuthorizeUrlResponse>(`/sso/providers/${provider}/authorize`, {
        params: { redirect_uri: redirectUri },
      }),
    callback: async (provider: string, data: SsoTypes.SsoCallbackRequest) => {
      const r = await this.request<AuthTypes.SSOLoginResponse>(`/sso/providers/${provider}/callback`, {
        method: 'POST',
        body: JSON.stringify(data),
      });
      this.setToken(r.access_token, r.refresh_token);
      return r;
    },
    getUserInfo: () => this.request<SsoTypes.SsoUserInfo>('/sso/userinfo'),
    unlinkProvider: (provider: string) =>
      this.request<MessageResponse>(`/sso/unlink/${provider}`, { method: 'DELETE' }),
  };

  // ========================================================================
  // MAILING SERVICE
  // ========================================================================

  mailing = {
    health: () => this.request<HealthResponse>('/mailing/health'),
    send: (data: MailingTypes.SendEmailRequest) =>
      this.request<MessageResponse>('/mailing/send', { method: 'POST', body: JSON.stringify(data) }),
    listSentEmails: (params?: Record<string, string>) =>
      this.request<MailingTypes.SentEmailsResponse>('/mailing/admin/emails', { params }),
    getSentEmail: (emailId: string) =>
      this.request<MailingTypes.EmailRecord>(`/mailing/admin/emails/${emailId}`),
    clearSentEmails: () => this.request<MessageResponse>('/mailing/admin/emails', { method: 'DELETE' }),
    listTokens: () => this.request<MailingTypes.MailingTokenList>('/mailing/admin/tokens'),
    verifyToken: (data: MailingTypes.VerifyTokenRequest) =>
      this.request<MailingTypes.VerifyTokenResponse>('/mailing/verify-token', {
        method: 'POST',
        body: JSON.stringify(data),
      }),
  };

  // ========================================================================
  // TENANTS SERVICE
  // ========================================================================

  tenants = {
    health: () => this.request<HealthResponse>('/tenants/health'),
    list: (params?: Record<string, string>) =>
      this.request<{ data: TenantTypes.Workspace[]; total: number }>('/tenants/', { params }),
    get: (tenantId: string) => this.request<TenantTypes.Tenant>(`/tenants/${tenantId}`),
    create: (data: TenantTypes.TenantCreateRequest) =>
      this.request<TenantTypes.Tenant>('/tenants/', { method: 'POST', body: JSON.stringify(data) }),
    update: (tenantId: string, data: TenantTypes.TenantUpdateRequest) =>
      this.request<TenantTypes.Tenant>(`/tenants/${tenantId}`, {
        method: 'PUT',
        body: JSON.stringify(data),
      }),
    delete: (tenantId: string) =>
      this.request<MessageResponse>(`/tenants/${tenantId}`, { method: 'DELETE' }),
    getSettings: (tenantId: string) =>
      this.request<TenantTypes.TenantSettings>(`/tenants/${tenantId}/settings`),
    updateSettings: (tenantId: string, data: TenantTypes.TenantSettingsUpdateRequest) =>
      this.request<TenantTypes.TenantSettings>(`/tenants/${tenantId}/settings`, {
        method: 'PUT',
        body: JSON.stringify(data),
      }),
    getBranding: (tenantId: string) =>
      this.request<TenantTypes.TenantBranding>(`/tenants/${tenantId}/branding`),
    updateBranding: (tenantId: string, data: TenantTypes.BrandingUpdateRequest) =>
      this.request<TenantTypes.TenantBranding>(`/tenants/${tenantId}/branding`, {
        method: 'PUT',
        body: JSON.stringify(data),
      }),
    /** Rows counted now in the caller's own tenant. */
    getUsage: () => this.request<TenantTypes.TenantUsage>('/tenants/current/usage'),
    getUsageHistory: (tenantId: string) =>
      this.request<TenantTypes.TenantUsageHistory>(`/tenants/${tenantId}/usage/history`),
  };

  // ========================================================================
  // USERS SERVICE
  // ========================================================================

  users = {
    health: () => this.request<HealthResponse>('/users/health'),
    list: (params?: Record<string, string>) =>
      this.request<PaginatedResponse<UserTypes.User>>('/users/', { params }),
    get: (userId: string) => this.request<UserTypes.User>(`/users/${userId}`),
    create: (data: UserTypes.UserCreateRequest) =>
      this.request<UserTypes.UserWithPassword>('/users/', { method: 'POST', body: JSON.stringify(data) }),
    resetPassword: (userId: string) =>
      this.request<UserTypes.UserWithPassword>(`/users/${userId}/password`, { method: 'POST' }),
    update: (userId: string, data: UserTypes.UserUpdateRequest) =>
      this.request<UserTypes.User>(`/users/${userId}`, {
        method: 'PUT',
        body: JSON.stringify(data),
      }),
    delete: (userId: string) =>
      this.request<UserTypes.User>(`/users/${userId}`, { method: 'DELETE' }),
    getActivity: (userId: string) =>
      this.request<UserTypes.UserActivity>(`/users/${userId}/activity`),
  };

  // ========================================================================
  // CANDIDATES SERVICE
  // ========================================================================

  candidates = {
    health: () => this.request<HealthResponse>('/candidates/health'),
    list: (params?: Record<string, string>) =>
      this.request<CandidateTypes.CandidateListResponse>('/candidates/', { params }),
    get: (candidateId: string) =>
      this.request<CandidateTypes.CandidateDetail>(`/candidates/${candidateId}`),
    create: (data: CandidateTypes.CandidateCreateRequest) =>
      this.request<CandidateTypes.CandidateCreateResponse>('/candidates/', {
        method: 'POST',
        body: JSON.stringify(data),
      }),
    update: (candidateId: string, data: CandidateTypes.CandidateUpdateRequest) =>
      this.request<CandidateTypes.CandidateUpdateResponse>(`/candidates/${candidateId}`, {
        method: 'PUT',
        body: JSON.stringify(data),
      }),
    delete: (candidateId: string) =>
      this.request<CandidateTypes.CandidateDeleteResponse>(`/candidates/${candidateId}`, {
        method: 'DELETE',
      }),
    enrich: (candidateId: string) =>
      this.request<CandidateTypes.EnrichmentTaskResponse>(`/candidates/${candidateId}/enrich`, {
        method: 'POST',
      }),
    match: (candidateId: string) =>
      this.request<CandidateTypes.MatchCandidateResponse>(`/candidates/${candidateId}/match`, {
        method: 'POST',
      }),
    bulkDelete: (candidateIds: string[]) =>
      this.request<MessageResponse>('/candidates/bulk-delete', {
        method: 'POST',
        body: JSON.stringify({ ids: candidateIds }),
      }),
    export: (format: 'csv' | 'xlsx' | 'pdf', candidateIds?: string[]) =>
      this.request<{ url: string; data?: string }>('/candidates/export', {
        method: 'POST',
        body: JSON.stringify({ format, ids: candidateIds }),
      }),
  };

  // ========================================================================
  // RESUMES SERVICE
  // ========================================================================

  /** The signed-in person's own documents. Nobody else can read them. */
  resumes = {
    list: () => this.request<ResumeTypes.DocumentList>('/resumes/'),
    upload: (file: File) => {
      const body = new FormData();
      body.append('file', file);
      return this.request<ResumeTypes.Document>('/resumes/upload', { method: 'POST', body });
    },
    get: (id: string) => this.request<ResumeTypes.DocumentDetail>(`/resumes/${id}`),
    remove: (id: string) =>
      this.request<ResumeTypes.DeletionResult>(`/resumes/${id}`, { method: 'DELETE' }),
    /** Call only after the person agreed to AI processing of this document. */
    startExtraction: (id: string) =>
      this.request<ResumeTypes.Extraction>(`/resumes/${id}/extractions`, {
        method: 'POST',
        body: JSON.stringify({ consent_to_ai_processing: true }),
      }),
    getExtraction: (id: string, extractionId: string) =>
      this.request<ResumeTypes.Extraction>(`/resumes/${id}/extractions/${extractionId}`),
    cancelExtraction: (id: string, extractionId: string) =>
      this.request<ResumeTypes.Extraction>(`/resumes/${id}/extractions/${extractionId}/cancel`, {
        method: 'POST',
      }),
    reviewClaim: (id: string, claimId: string, review: ResumeTypes.ClaimReview) =>
      this.request<ResumeTypes.Claim>(`/resumes/${id}/claims/${claimId}`, {
        method: 'PATCH',
        body: JSON.stringify(review),
      }),
  };

  guides = {
    ofJob: (jobId: string) => this.request<GuideTypes.OfJob>('/interview-guides', { params: { job_id: jobId } }),
    start: (jobId: string, origin: 'ai' | 'person', language: 'en' | 'fr') =>
      this.request<GuideTypes.Guide>('/interview-guides', { method: 'POST', body: JSON.stringify({ job_id: jobId, origin, language }) }),
    edit: (id: string, questions: GuideTypes.Question[]) =>
      this.request<GuideTypes.Guide>(`/interview-guides/${id}/questions`, { method: 'PUT', body: JSON.stringify({ questions }) }),
    /** Sends the questions on the screen, so nobody approves something they did not see. */
    approve: (id: string, questions: GuideTypes.Question[], acceptWarnings: boolean) =>
      this.request<GuideTypes.Guide>(`/interview-guides/${id}/approve`, {
        method: 'POST',
        body: JSON.stringify({ questions, accept_warnings: acceptWarnings }),
      }),
    discard: (id: string) => this.request<void>(`/interview-guides/${id}`, { method: 'DELETE' }),
  };

  letters = {
    waiting: () => this.request<LetterTypes.Waiting[]>('/decision-letters/waiting'),
    create: (decisionId: string) =>
      this.request<LetterTypes.Letter & { code: string }>('/decision-letters', { method: 'POST', body: JSON.stringify({ decision_id: decisionId }) }),
    revoke: (id: string) => this.request<LetterTypes.Letter>(`/decision-letters/${id}/revoke`, { method: 'POST' }),
    reply: (id: string, reply: string) =>
      this.request<LetterTypes.Letter>(`/decision-letters/${id}/reply`, { method: 'POST', body: JSON.stringify({ reply }) }),
    /** The next two need no account, only the code. */
    open: (code: string) => this.request<LetterTypes.Open>('/decision-letters/open', { method: 'POST', body: JSON.stringify({ code }) }),
    answer: (code: string, answer: string) =>
      this.request<LetterTypes.Open>('/decision-letters/answer', { method: 'POST', body: JSON.stringify({ code, answer }) }),
  };

  transcripts = {
    get: (interviewId: string) => this.request<TranscriptTypes.Transcript>(`/interview-transcripts?interview_id=${encodeURIComponent(interviewId)}`),
    ask: (interviewId: string) =>
      this.request<TranscriptTypes.Transcript & { code: string }>('/interview-transcripts', { method: 'POST', body: JSON.stringify({ interview_id: interviewId }) }),
    putText: (id: string, text: string) =>
      this.request<TranscriptTypes.Transcript>(`/interview-transcripts/${id}/text`, { method: 'PUT', body: JSON.stringify({ text }) }),
    deleteText: (id: string) => this.request<TranscriptTypes.Transcript>(`/interview-transcripts/${id}/text`, { method: 'DELETE' }),
    addEvidence: (id: string, data: TranscriptTypes.Quote) =>
      this.request<ApplicationTypes.Evidence>(`/interview-transcripts/${id}/evidence`, { method: 'POST', body: JSON.stringify(data) }),
    /** The next two need no account, only the code. */
    open: (code: string) => this.request<TranscriptTypes.Open>('/interview-transcripts/open', { method: 'POST', body: JSON.stringify({ code }) }),
    answer: (code: string, agree: boolean) =>
      this.request<TranscriptTypes.Open>('/interview-transcripts/answer', { method: 'POST', body: JSON.stringify({ code, agree }) }),
  };

  shares = {
    claims: () => this.request<ShareTypes.Claim[]>('/shares/claims'),
    list: () => this.request<ShareTypes.Share[]>('/shares'),
    create: (data: ShareTypes.Create) =>
      this.request<ShareTypes.Share & { code: string }>('/shares', { method: 'POST', body: JSON.stringify(data) }),
    revoke: (id: string) => this.request<ShareTypes.Share>(`/shares/${id}/revoke`, { method: 'POST' }),
    open: (code: string) => this.request<ShareTypes.Opened>('/shares/open', { method: 'POST', body: JSON.stringify({ code }) }),
  };

  brain = {
    status: () => this.request<{ available: boolean; reason: string | null }>('/brain/status'),
  };

  // ========================================================================
  // JOBS SERVICE
  // ========================================================================

  jobs = {
    health: () => this.request<HealthResponse>('/jobs/health'),
    list: (params?: Record<string, string>) =>
      this.request<JobTypes.JobListResponse>('/jobs/', { params }),
    get: (jobId: string) => this.request<JobTypes.JobDetail>(`/jobs/${jobId}`),
    create: (data: JobTypes.JobCreateRequest) =>
      this.request<JobTypes.JobCreateResponse>('/jobs/', {
        method: 'POST',
        body: JSON.stringify(data),
      }),
    update: (jobId: string, data: JobTypes.JobUpdateRequest) =>
      this.request<JobTypes.JobUpdateResponse>(`/jobs/${jobId}`, {
        method: 'PUT',
        body: JSON.stringify(data),
      }),
    delete: (jobId: string) =>
      this.request<JobTypes.JobDeleteResponse>(`/jobs/${jobId}`, { method: 'DELETE' }),
    bulkDelete: (jobIds: string[]) =>
      this.request<MessageResponse>('/jobs/bulk-delete', {
        method: 'POST',
        body: JSON.stringify({ ids: jobIds }),
      }),
    export: (format: 'csv' | 'xlsx' | 'pdf', jobIds?: string[]) =>
      this.request<{ url: string; data?: string }>('/jobs/export', {
        method: 'POST',
        body: JSON.stringify({ format, ids: jobIds }),
      }),
    getMatchedCandidates: (jobId: string) =>
      this.request<JobTypes.MatchedCandidatesResponse>(`/jobs/${jobId}/candidates`),
  };

  // ========================================================================
  // APPLICATIONS AND REVIEWS
  // ========================================================================

  applications = {
    list: (params?: Record<string, string>) => this.request<ApplicationTypes.List>('/reviews', { params }),
    get: (id: string) => this.request<ApplicationTypes.Detail>(`/reviews/${id}`),
    ofCandidate: (candidateId: string) =>
      this.request<{ data: ApplicationTypes.OfCandidate[] }>(`/candidates/${candidateId}/applications`),
    add: (candidateId: string, jobId: string) =>
      this.request<{ id: string }>(`/candidates/${candidateId}/apply`, {
        method: 'POST',
        body: JSON.stringify({ job_id: jobId }),
      }),
    /** Moves between open stages only. An offer, a hire or a rejection goes through `decide`. */
    move: (candidateId: string, id: string, stage: ApplicationTypes.Stage) =>
      this.request<unknown>(`/candidates/${candidateId}/applications/${id}/stage`, {
        method: 'PUT',
        body: JSON.stringify({ stage }),
      }),
    addEvidence: (id: string, data: ApplicationTypes.EvidenceCreate) =>
      this.request<ApplicationTypes.Evidence>(`/reviews/${id}/evidence`, { method: 'POST', body: JSON.stringify(data) }),
    removeEvidence: (id: string, evidenceId: string) =>
      this.request<void>(`/reviews/${id}/evidence/${evidenceId}`, { method: 'DELETE' }),
    decide: (id: string, data: ApplicationTypes.DecisionCreate) =>
      this.request<ApplicationTypes.Decision>(`/reviews/${id}/decisions`, { method: 'POST', body: JSON.stringify(data) }),
  };

  // ========================================================================
  // INTERVIEWS SERVICE
  // ========================================================================

  interviews = {
    health: () => this.request<HealthResponse>('/interviews/health'),
    list: (params?: Record<string, string>) =>
      this.request<InterviewTypes.InterviewListResponse>('/interviews/', { params }),
    get: (interviewId: string) =>
      this.request<InterviewTypes.InterviewDetail>(`/interviews/${interviewId}`),
    create: (data: InterviewTypes.InterviewCreate) =>
      this.request<InterviewTypes.InterviewDetail>('/interviews/', {
        method: 'POST',
        body: JSON.stringify(data),
      }),
    update: (interviewId: string, data: InterviewTypes.InterviewUpdate) =>
      this.request<{ id: string; updated: boolean }>(`/interviews/${interviewId}`, {
        method: 'PUT',
        body: JSON.stringify(data),
      }),
    cancel: (interviewId: string, reason: string) =>
      this.request<{ id: string; status: string }>(`/interviews/${interviewId}/cancel`, {
        method: 'POST',
        body: JSON.stringify({ reason, notify_candidate: false }),
      }),
    start: (interviewId: string) =>
      this.request<InterviewTypes.InterviewDetail>(`/interviews/${interviewId}/start`, {
        method: 'POST',
      }),
    complete: (interviewId: string) =>
      this.request<InterviewTypes.InterviewDetail>(`/interviews/${interviewId}/complete`, {
        method: 'POST',
      }),
    submitFeedback: (interviewId: string, data: InterviewTypes.InterviewFeedback) =>
      this.request<MessageResponse>(`/interviews/${interviewId}/feedback`, {
        method: 'POST',
        body: JSON.stringify(data),
      }),
    getAnalytics: (interviewId: string) =>
      this.request<InterviewTypes.InterviewAnalytics>(`/interviews/${interviewId}/analytics`),
  };

  // ========================================================================
  // VIDEO ROOMS SERVICE
  // ========================================================================

  videoRooms = {
    list: (params?: Record<string, string>) =>
      this.request<VideoRoomTypes.VideoRoomListResponse>('/video-rooms/', { params }),
    get: (roomId: string) =>
      this.request<VideoRoomTypes.VideoRoom>(`/video-rooms/${roomId}`),
    create: (data: VideoRoomTypes.VideoRoomCreate) =>
      this.request<VideoRoomTypes.VideoRoom>('/video-rooms/', {
        method: 'POST',
        body: JSON.stringify(data),
      }),
    update: (roomId: string, data: VideoRoomTypes.VideoRoomUpdate) =>
      this.request<VideoRoomTypes.VideoRoom>(`/video-rooms/${roomId}`, {
        method: 'PUT',
        body: JSON.stringify(data),
      }),
    delete: (roomId: string) =>
      this.request<MessageResponse>(`/video-rooms/${roomId}`, { method: 'DELETE' }),
    startRecording: (roomId: string) =>
      this.request<VideoRoomTypes.RecordingInfo>(`/video-rooms/${roomId}/recording/start`, {
        method: 'POST',
      }),
    stopRecording: (roomId: string) =>
      this.request<VideoRoomTypes.RecordingInfo>(`/video-rooms/${roomId}/recording/stop`, {
        method: 'POST',
      }),
    getRecording: (roomId: string) =>
      this.request<VideoRoomTypes.RecordingInfo>(`/video-rooms/${roomId}/recording`),
    addNote: (roomId: string, content: string) =>
      this.request<VideoRoomTypes.VideoRoomNote>(`/video-rooms/${roomId}/notes`, {
        method: 'POST',
        body: JSON.stringify({ content }),
      }),
    listNotes: (roomId: string) =>
      this.request<VideoRoomTypes.VideoRoomNote[]>(`/video-rooms/${roomId}/notes`),
    updateNote: (roomId: string, noteId: string, content: string) =>
      this.request<VideoRoomTypes.VideoRoomNote>(`/video-rooms/${roomId}/notes/${noteId}`, {
        method: 'PUT',
        body: JSON.stringify({ content }),
      }),
    deleteNote: (roomId: string, noteId: string) =>
      this.request<MessageResponse>(`/video-rooms/${roomId}/notes/${noteId}`, { method: 'DELETE' }),
  };

  // ========================================================================
  // PPE SERVICE (Programming Practice Environment)
  // ========================================================================

  ppe = {
    health: () => this.request<HealthResponse>('/ppe/health'),
    listProblems: (params?: Record<string, string>) =>
      this.request<ListResponse<PpeTypes.PpeProblem> | PpeTypes.PpeProblem[]>('/ppe/problems', {
        params,
      }),
    getProblem: (problemId: string) =>
      this.request<PpeTypes.PpeProblem>(`/ppe/problems/${problemId}`),
    createSession: (data: PpeTypes.PPESessionCreate) =>
      this.request<PpeTypes.PpeSession>('/ppe/sessions', {
        method: 'POST',
        body: JSON.stringify(data),
      }),
    getSession: (sessionId: string) =>
      this.request<PpeTypes.PpeSession>(`/ppe/sessions/${sessionId}`),
    executeCode: (sessionId: string, data: PpeTypes.CodeSubmission) =>
      this.request<PpeTypes.CodeExecutionResult>(`/ppe/sessions/${sessionId}/execute`, {
        method: 'POST',
        body: JSON.stringify(data),
      }),
    requestHint: (sessionId: string, data?: PpeTypes.HintRequest) =>
      this.request<PpeTypes.HintResponse>(`/ppe/sessions/${sessionId}/hint`, {
        method: 'POST',
        body: JSON.stringify(data || {}),
      }),
  };

  // ========================================================================
  // AI ORCHESTRATOR
  // ========================================================================

  ai = {
    health: () => this.request<HealthResponse>('/ai/health'),
    listAgents: () => this.request<AiTypes.AgentListResponse>('/ai/agents'),
    getAgentCapabilities: (agentType: string) =>
      this.request<AiTypes.AgentCapability>(`/ai/agents/${agentType}/capabilities`),
    orchestrate: (data: AiTypes.OrchestrateRequest) =>
      this.request<AiTypes.OrchestrateResponse>('/ai/orchestrate', {
        method: 'POST',
        body: JSON.stringify(data),
      }),
    createTask: (data: AiTypes.CreateTaskRequest) =>
      this.request<AiTypes.AiTask>('/ai/tasks', { method: 'POST', body: JSON.stringify(data) }),
    getTask: (taskId: string) => this.request<AiTypes.AiTask>(`/ai/tasks/${taskId}`),
    getTaskResult: (taskId: string) =>
      this.request<Record<string, unknown>>(`/ai/tasks/${taskId}/result`),
    conversations: {
      list: (params?: Record<string, string>) => {
        const p: Record<string, string> = { ...(params || {}) };
        return this.request<AiTypes.AiConversationListResponse>('/ai/conversations', { params: p });
      },
      get: (conversationId: string) =>
        this.request<AiTypes.AiConversationDetail>(`/ai/conversations/${conversationId}`),
      create: (data: AiTypes.AiConversationCreateRequest) =>
        this.request<AiTypes.AiConversationDetail>('/ai/conversations', {
          method: 'POST',
          body: JSON.stringify(data),
        }),
      update: (conversationId: string, data: AiTypes.AiConversationUpdateRequest) =>
        this.request<AiTypes.AiConversationDetail>(`/ai/conversations/${conversationId}`, {
          method: 'PUT',
          body: JSON.stringify(data),
        }),
      delete: (conversationId: string) =>
        this.request<MessageResponse>(`/ai/conversations/${conversationId}`, {
          method: 'DELETE',
        }),
      listMessages: (conversationId: string) =>
        this.request<{ messages: AiTypes.AiConversationMessage[] }>(
          `/ai/conversations/${conversationId}/messages`
        ),
      addMessage: (
        conversationId: string,
        data: AiTypes.AiConversationMessageCreateRequest
      ) =>
        this.request<AiTypes.AiConversationMessage>(
          `/ai/conversations/${conversationId}/messages`,
          { method: 'POST', body: JSON.stringify(data) }
        ),
    },
  };

  // ========================================================================
  // ANALYTICS SERVICE
  // ========================================================================

  analytics = {
    health: () => this.request<HealthResponse>('/analytics/health'),
    getDashboard: (timeRange: string = '7d') =>
      this.request<AnalyticsTypes.DashboardData>('/analytics/dashboard', {
        params: { time_range: timeRange },
      }),
    getPipeline: () => this.request<AnalyticsTypes.PipelineData>('/analytics/pipeline'),
    getAiPerformance: () =>
      this.request<AnalyticsTypes.AiPerformance>('/analytics/ai-performance'),
    getRecruiterProductivity: () =>
      this.request<AnalyticsTypes.RecruiterProductivity>('/analytics/recruiter-productivity'),
    getTimeToHire: () =>
      this.request<AnalyticsTypes.TimeToHire>('/analytics/time-to-hire'),
    generateReport: (data: AnalyticsTypes.GenerateReportRequest) =>
      this.request<AnalyticsTypes.Report>('/analytics/reports', {
        method: 'POST',
        body: JSON.stringify(data),
      }),
    getReport: (reportId: string) =>
      this.request<AnalyticsTypes.Report>(`/analytics/reports/${reportId}`),
  };

  // ========================================================================
  // EXPORTS / SCHEDULED REPORTS
  // ========================================================================

  exports = {
    list: (params?: Record<string, string>) =>
      this.request<unknown>('/exports', { params }),
    listScheduled: () =>
      this.request<unknown>('/exports/schedule', {}),
    schedule: (data: {
      type: string;
      format: string;
      frequency: string;
      recipients: string[];
      start_date?: string;
      end_date?: string;
    }) =>
      this.request<unknown>('/exports/schedule', {
        method: 'POST',
        body: JSON.stringify(data),
      }),
    deleteScheduled: (id: string) =>
      this.request<MessageResponse>(`/exports/schedule/${id}`, { method: 'DELETE' }),
    generate: (data: {
      type: string;
      format: 'csv' | 'xlsx' | 'pdf';
      start_date?: string;
      end_date?: string;
      department?: string;
      location?: string;
      job_id?: string;
    }) =>
      this.request<{ id?: string; url?: string; download_url?: string; name?: string; size?: number }>(
        '/exports',
        { method: 'POST', body: JSON.stringify(data) },
      ),
  };

  // ========================================================================
  // WORKFLOWS SERVICE
  // ========================================================================

  workflows = {
    health: () => this.request<HealthResponse>('/workflows/health'),
    list: (params?: Record<string, string>) =>
      this.request<WorkflowTypes.WorkflowListResponse>('/workflows/', { params }),
    get: (workflowId: string) =>
      this.request<WorkflowTypes.Workflow>(`/workflows/${workflowId}`),
    create: (data: WorkflowTypes.WorkflowCreate) =>
      this.request<WorkflowTypes.Workflow>('/workflows/', {
        method: 'POST',
        body: JSON.stringify(data),
      }),
    update: (workflowId: string, data: WorkflowTypes.WorkflowUpdate) =>
      this.request<WorkflowTypes.Workflow>(`/workflows/${workflowId}`, {
        method: 'PUT',
        body: JSON.stringify(data),
      }),
    delete: (workflowId: string) =>
      this.request<MessageResponse>(`/workflows/${workflowId}`, { method: 'DELETE' }),
    trigger: (workflowId: string, data?: Record<string, unknown>) =>
      this.request<WorkflowTypes.WorkflowExecution>(`/workflows/${workflowId}/trigger`, {
        method: 'POST',
        body: JSON.stringify(data || {}),
      }),
    activate: (workflowId: string) =>
      this.request<WorkflowTypes.Workflow>(`/workflows/${workflowId}/activate`, {
        method: 'POST',
      }),
    deactivate: (workflowId: string) =>
      this.request<WorkflowTypes.Workflow>(`/workflows/${workflowId}/deactivate`, {
        method: 'POST',
      }),
    listExecutions: (workflowId: string) =>
      this.request<WorkflowTypes.ExecutionListResponse>(`/workflows/${workflowId}/executions`),
  };

  // ========================================================================
  // NOTIFICATIONS SERVICE
  // ========================================================================

  notifications = {
    health: () => this.request<HealthResponse>('/notifications/health'),
    list: (params?: Record<string, string>) =>
      this.request<NotificationTypes.NotificationListResponse>('/notifications/', { params }),
    get: (notificationId: string) =>
      this.request<NotificationTypes.Notification>(`/notifications/${notificationId}`),
    create: (data: NotificationTypes.NotificationCreate) =>
      this.request<NotificationTypes.Notification>('/notifications/', {
        method: 'POST',
        body: JSON.stringify(data),
      }),
    update: (notificationId: string, data: NotificationTypes.NotificationUpdate) =>
      this.request<NotificationTypes.Notification>(`/notifications/${notificationId}`, {
        method: 'PUT',
        body: JSON.stringify(data),
      }),
    delete: (notificationId: string) =>
      this.request<MessageResponse>(`/notifications/${notificationId}`, { method: 'DELETE' }),
    markRead: (notificationId: string) =>
      this.request<MessageResponse>(`/notifications/${notificationId}/read`, { method: 'POST' }),
    markAllRead: () =>
      this.request<MessageResponse>('/notifications/read-all', { method: 'POST' }),
    getPreferences: () =>
      this.request<NotificationTypes.NotificationPreferences>('/notifications/preferences'),
    updatePreferences: (data: NotificationTypes.PreferencesUpdate) =>
      this.request<NotificationTypes.NotificationPreferences>('/notifications/preferences', {
        method: 'PUT',
        body: JSON.stringify(data),
      }),
    // Channels (push devices, email, etc.)
    listChannels: () =>
      this.request<NotificationTypes.NotificationChannelsResponse>('/notifications/channels'),
    addChannel: (data: NotificationTypes.ChannelCreateRequest) =>
      this.request<NotificationTypes.NotificationChannel>('/notifications/channels', {
        method: 'POST',
        body: JSON.stringify(data),
      }),
    removeChannel: (channelId: string) =>
      this.request<MessageResponse>(`/notifications/channels/${channelId}`, { method: 'DELETE' }),
    verifyChannel: (channelId: string) =>
      this.request<NotificationTypes.NotificationChannel>(`/notifications/channels/${channelId}/verify`, {
        method: 'POST',
      }),
    listPushDevices: () =>
      this.request<NotificationTypes.PushDeviceListResponse>('/notifications/push/devices'),
    registerPushDevice: (data: NotificationTypes.PushDeviceRegisterRequest) =>
      this.request<NotificationTypes.PushDeviceRegisterResponse>('/notifications/push/devices', {
        method: 'POST',
        body: JSON.stringify(data),
      }),
    unregisterPushDevice: (deviceId: string) =>
      this.request<MessageResponse>(`/notifications/push/devices/${deviceId}`, { method: 'DELETE' }),
  };

  // ========================================================================
  // TAGS SERVICE
  // ========================================================================

  tags = {
    health: () => this.request<HealthResponse>('/tags/health'),
    list: (params?: Record<string, string>) => {
      const p: Record<string, string> = { ...(params || {}) };
      return this.request<TagTypes.TagListResponse>('/tags/', { params: p });
    },
    get: (tagId: string) => this.request<TagTypes.Tag>('/tags/' + tagId),
    create: (data: TagTypes.TagCreateRequest) =>
      this.request<TagTypes.Tag>('/tags/', { method: 'POST', body: JSON.stringify(data) }),
    update: (tagId: string, data: TagTypes.TagUpdateRequest) =>
      this.request<TagTypes.Tag>('/tags/' + tagId, { method: 'PUT', body: JSON.stringify(data) }),
    delete: (tagId: string) =>
      this.request<MessageResponse>('/tags/' + tagId, { method: 'DELETE' }),
    attachToCandidate: (tagId: string, candidateId: string) =>
      this.request<MessageResponse>('/tags/' + tagId + '/candidates/' + candidateId, {
        method: 'POST',
      }),
    detachFromCandidate: (tagId: string, candidateId: string) =>
      this.request<MessageResponse>('/tags/' + tagId + '/candidates/' + candidateId, {
        method: 'DELETE',
      }),
    attachToJob: (tagId: string, jobId: string) =>
      this.request<MessageResponse>('/tags/' + tagId + '/jobs/' + jobId, { method: 'POST' }),
    detachFromJob: (tagId: string, jobId: string) =>
      this.request<MessageResponse>('/tags/' + tagId + '/jobs/' + jobId, { method: 'DELETE' }),
  };

  // ========================================================================
  // ACTIVITY FEED SERVICE
  // ========================================================================

  activity = {
    health: () => this.request<HealthResponse>('/activity/health'),
    list: (filters?: ActivityTypes.ActivityFilter) => {
      const params: Record<string, string> = {};
      if (!filters) return this.request<ActivityTypes.ActivityFeedResponse>('/activity/', { params });
      if (filters.actor_id) params.actor_id = filters.actor_id;
      if (filters.action) params.action = String(filters.action);
      if (filters.entity_type) params.entity_type = String(filters.entity_type);
      if (filters.target_id) params.target_id = filters.target_id;
      if (filters.target_type) params.target_type = String(filters.target_type);
      if (filters.from) params.from = filters.from;
      if (filters.to) params.to = filters.to;
      if (filters.search) params.search = filters.search;
      if (filters.page !== undefined) params.page = String(filters.page);
      if (filters.page_size !== undefined) params.page_size = String(filters.page_size);
      return this.request<ActivityTypes.ActivityFeedResponse>('/activity/', { params });
    },
    getTypes: () =>
      this.request<ActivityTypes.ActivityTypesResponse>('/activity/types'),
  };

  // ========================================================================
  // COMPLIANCE SERVICE
  // ========================================================================

  compliance = {
    health: () => this.request<HealthResponse>('/compliance/health'),
    getStatus: () => this.request<ComplianceTypes.ComplianceStatus>('/compliance/status'),
    listPolicies: () =>
      this.request<ComplianceTypes.CompliancePolicy[]>('/compliance/policies'),
    getRetention: () =>
      this.request<ComplianceTypes.RetentionPolicy>('/compliance/retention'),
    getAuditLog: (params?: Record<string, string>) =>
      this.request<ComplianceTypes.AuditLogResponse>('/compliance/audit-log', { params }),
    createAuditEntry: (data: ComplianceTypes.AuditEntryIn) =>
      this.request<ComplianceTypes.AuditEntry>('/compliance/audit-log', {
        method: 'POST',
        body: JSON.stringify(data),
      }),
    recordConsent: (data: ComplianceTypes.ConsentRecordRequest) =>
      this.request<ComplianceTypes.ConsentRecord>('/compliance/consent', {
        method: 'POST',
        body: JSON.stringify(data),
      }),
    listConsent: (params?: Record<string, string>) =>
      this.request<ComplianceTypes.ConsentListResponse>('/compliance/consent', { params }),
    requestDataExport: (data: ComplianceTypes.DataExportRequest) =>
      this.request<ComplianceTypes.DataExportJob>('/compliance/data-export', {
        method: 'POST',
        body: JSON.stringify(data),
      }),
    getDataExport: (exportId: string) =>
      this.request<ComplianceTypes.DataExportJob>(`/compliance/data-export/${exportId}`),
    requestDataDeletion: (data: ComplianceTypes.DataDeletionRequestIn) =>
      this.request<ComplianceTypes.DataExportJob>('/compliance/data-deletion', {
        method: 'POST',
        body: JSON.stringify(data),
      }),
    runCheck: (data?: ComplianceTypes.ComplianceCheckRequest) =>
      this.request<ComplianceTypes.ComplianceCheckResult>('/compliance/check', {
        method: 'POST',
        body: JSON.stringify(data || {}),
      }),
    getReport: () =>
      this.request<ComplianceTypes.ComplianceReport>('/compliance/report'),
  };

  // ========================================================================
  // BILLING SERVICE
  // ========================================================================

  billing = {
    health: () => this.request<HealthResponse>('/billing/health'),

    // Plans
    listPlans: () => this.request<BillingTypes.PlanListResponse>('/billing/plans'),
    getPlan: (planId: string) => this.request<BillingTypes.Plan>(`/billing/plans/${planId}`),

    // Customer
    getCustomer: () => this.request<BillingTypes.BillingCustomer>('/billing/customer'),
    updateCustomer: (data: BillingTypes.CustomerUpdateRequest) =>
      this.request<BillingTypes.BillingCustomer>('/billing/customer', {
        method: 'PUT',
        body: JSON.stringify(data),
      }),

    // Payment methods
    setupPaymentMethod: () =>
      this.request<BillingTypes.SetupIntentResponse>('/billing/payment-methods/setup', {
        method: 'POST',
      }),
    listMyPaymentMethods: () =>
      this.request<BillingTypes.PaymentMethod[]>('/billing/payment-methods/mine'),
    addMyPaymentMethod: (data: BillingTypes.AddPaymentMethodBody) =>
      this.request<BillingTypes.PaymentMethod>('/billing/payment-methods/mine', {
        method: 'POST',
        body: JSON.stringify(data),
      }),
    removeMyPaymentMethod: (pmId: string) =>
      this.request<MessageResponse>(`/billing/payment-methods/mine/${pmId}`, {
        method: 'DELETE',
      }),
    setDefaultPaymentMethod: (pmId: string) =>
      this.request<BillingTypes.PaymentMethod>(
        `/billing/payment-methods/mine/${pmId}/default`,
        { method: 'PUT' },
      ),

    // Invoices
    listMyInvoices: () =>
      this.request<BillingTypes.InvoiceListResponse>('/billing/invoices/mine'),
    getMyInvoice: (invoiceId: string) =>
      this.request<BillingTypes.Invoice>(`/billing/invoices/mine/${invoiceId}`),
    getMyInvoicePdf: (invoiceId: string) =>
      this.request<{ url: string } | Blob>(`/billing/invoices/mine/${invoiceId}/pdf`).catch(
        () => ({ url: '' } as { url: string }),
      ),

    // Usage
    getMyUsage: () => this.request<BillingTypes.UsageRecord[]>('/billing/usage/me'),
    recordUsage: (data: BillingTypes.UsageEvent) =>
      this.request<MessageResponse>('/billing/usage/record', {
        method: 'POST',
        body: JSON.stringify(data),
      }),

    // Coupons / Portal / Trial
    applyCoupon: (data: BillingTypes.CouponRequest) =>
      this.request<BillingTypes.CouponResult>('/billing/coupon', {
        method: 'POST',
        body: JSON.stringify(data),
      }),
    getPortalUrl: () => this.request<BillingTypes.PortalResponse>('/billing/portal'),
    startTrial: (data: BillingTypes.TrialRequest) =>
      this.request<BillingTypes.Subscription>('/billing/trial', {
        method: 'POST',
        body: JSON.stringify(data),
      }),

    // Admin
    adminListSubscriptions: (params?: Record<string, string>) =>
      this.request<PaginatedResponse<BillingTypes.AdminSubscription>>(
        '/billing/admin/subscriptions',
        { params },
      ),
    adminRefund: (data: BillingTypes.RefundRequest) =>
      this.request<MessageResponse>('/billing/admin/refund', {
        method: 'POST',
        body: JSON.stringify(data),
      }),
    adminCredit: (data: BillingTypes.CreditRequest) =>
      this.request<MessageResponse>('/billing/admin/credit', {
        method: 'POST',
        body: JSON.stringify(data),
      }),
    adminForceCancel: (subscriptionId: string) =>
      this.request<MessageResponse>(`/billing/admin/cancel/${subscriptionId}`, {
        method: 'POST',
      }),

    // Webhook
    stripeWebhook: (data: Record<string, unknown>) =>
      this.request<BillingTypes.WebhookResponse>('/billing/webhook', {
        method: 'POST',
        body: JSON.stringify(data),
      }),

    // Legacy endpoints
    getSubscriptionLegacy: () =>
      this.request<BillingTypes.Subscription>('/billing/subscription'),
    subscribeLegacy: (data: BillingTypes.CheckoutRequest) =>
      this.request<BillingTypes.CheckoutResponse>('/billing/subscribe', {
        method: 'POST',
        body: JSON.stringify(data),
      }),
    listInvoicesLegacy: () =>
      this.request<BillingTypes.InvoiceListResponse>('/billing/invoices'),
    getInvoiceLegacy: (invoiceId: string) =>
      this.request<BillingTypes.Invoice>(`/billing/invoices/${invoiceId}`),
    getUsageLegacy: () => this.request<BillingTypes.UsageRecord[]>('/billing/usage'),
    listPaymentMethodsLegacy: () =>
      this.request<BillingTypes.PaymentMethod[]>('/billing/payment-methods'),
    addPaymentMethodLegacy: (data: BillingTypes.AddPaymentMethodBody) =>
      this.request<BillingTypes.PaymentMethod>('/billing/payment-methods', {
        method: 'POST',
        body: JSON.stringify(data),
      }),
    deletePaymentMethodLegacy: (methodId: string) =>
      this.request<MessageResponse>(`/billing/payment-methods/${methodId}`, {
        method: 'DELETE',
      }),

    // Checkout
    createCheckout: (data: BillingTypes.CheckoutRequest) =>
      this.request<BillingTypes.CheckoutResponse>('/billing/checkout', {
        method: 'POST',
        body: JSON.stringify(data),
      }),

    // My subscription
    getMySubscription: () =>
      this.request<BillingTypes.Subscription>('/billing/subscription/me'),
    updateMySubscription: (data: BillingTypes.SubscriptionUpdateRequest) =>
      this.request<BillingTypes.Subscription>('/billing/subscription/me', {
        method: 'PUT',
        body: JSON.stringify(data),
      }),
    cancelMySubscription: (data?: BillingTypes.CancelSubscriptionRequest) =>
      this.request<BillingTypes.Subscription>('/billing/subscription/me', {
        method: 'DELETE',
        body: JSON.stringify(data || {}),
      }),
    resumeMySubscription: () =>
      this.request<BillingTypes.Subscription>('/billing/subscription/resume', {
        method: 'POST',
      }),
    pauseMySubscription: (data?: BillingTypes.PauseSubscriptionRequest) =>
      this.request<BillingTypes.Subscription>('/billing/subscription/pause', {
        method: 'POST',
        body: JSON.stringify(data || {}),
      }),
  };

  // ========================================================================
  // SUPPORT SERVICE
  // ========================================================================

  support = {
    health: () => this.request<HealthResponse>('/support/health'),
    stats: () => this.request<any>('/support/stats'),
    listTickets: (params?: { status?: string; priority?: string; limit?: number; offset?: number }) => {
      const p: Record<string, string> = {};
      if (params?.status) p.status = params.status;
      if (params?.priority) p.priority = params.priority;
      if (params?.limit) p.limit = String(params.limit);
      if (params?.offset) p.offset = String(params.offset);
      return this.request<any>('/support/tickets', { params: p });
    },
    getTicket: (id: string) => this.request<any>(`/support/tickets/${id}`),
    createTicket: (data: { subject: string; message: string; priority?: string; category?: string }) =>
      this.request<any>('/support/tickets', {
        method: 'POST',
        body: JSON.stringify(data),
      }),
    updateTicket: (id: string, data: any) =>
      this.request<any>(`/support/tickets/${id}`, {
        method: 'PUT',
        body: JSON.stringify(data),
      }),
    deleteTicket: (id: string) =>
      this.request<any>(`/support/tickets/${id}`, {
        method: 'DELETE',
      }),
    closeTicket: (id: string) =>
      this.request<any>(`/support/tickets/${id}/close`, {
        method: 'POST',
      }),
    reopenTicket: (id: string) =>
      this.request<any>(`/support/tickets/${id}/reopen`, {
        method: 'POST',
      }),
    addMessage: (id: string, message: string) =>
      this.request<any>(`/support/tickets/${id}/messages`, {
        method: 'POST',
        body: JSON.stringify({ message }),
      }),
    listMessages: (id: string) =>
      this.request<any>(`/support/tickets/${id}/messages`),
  };

  // Public: works without an account.
  contact = {
    send: (data: { name: string; email: string; organization?: string; intent: ContactIntent; message: string }) =>
      this.request<{ id: string }>('/contact', { method: 'POST', body: JSON.stringify(data) }),
    list: () => this.request<ContactMessage[]>('/contact'),
    erase: (id: string) => this.request<void>(`/contact/${id}`, { method: 'DELETE' }),
  };

  // Deprecated aliases
  listSupportTickets = this.support.listTickets;
  createSupportTicket = this.support.createTicket;

  // ========================================================================
  // SEARCH SERVICE (vector_search_service)
  // ========================================================================

  search = {
    health: () => this.request<HealthResponse>('/search/health'),
    searchCandidates: (data: SearchTypes.CandidateSearchRequest) =>
      this.request<SearchTypes.SearchResponse>('/search/candidates', {
        method: 'POST',
        body: JSON.stringify(data),
      }),
    searchJobs: (data: SearchTypes.JobSearchRequest) =>
      this.request<SearchTypes.SearchResponse>('/search/jobs', {
        method: 'POST',
        body: JSON.stringify(data),
      }),
    generateEmbedding: (data: SearchTypes.EmbeddingRequest) =>
      this.request<SearchTypes.Embedding>('/search/embeddings', {
        method: 'POST',
        body: JSON.stringify(data),
      }),
    getEmbedding: (embeddingId: string) =>
      this.request<SearchTypes.Embedding>(`/search/embeddings/${embeddingId}`),
    similaritySearch: (data: SearchTypes.SimilarityRequest) =>
      this.request<SearchTypes.SearchResponse>('/search/similarity', {
        method: 'POST',
        body: JSON.stringify(data),
      }),
  };

  // ========================================================================
  // WEBSOCKET SERVICE
  // ========================================================================

  ws = {
    health: () => this.request<WebSocketTypes.WsHealth>('/ws/health'),
    broadcast: (data: WebSocketTypes.BroadcastRequest) =>
      this.request<MessageResponse>('/ws/broadcast', {
        method: 'POST',
        body: JSON.stringify(data),
      }),
    listConnections: () =>
      this.request<WebSocketTypes.WsConnectionList>('/ws/connections'),
    getBroadcastLog: () =>
      this.request<WebSocketTypes.BroadcastLog>('/ws/broadcast-log'),
  };

  // ========================================================================
  // RESUME ANALYSIS
  // ========================================================================

  resumeAnalysis = {
    health: () => this.request<HealthResponse>('/resume-analysis/health'),
    analyze: (data: ResumeAnalysisTypes.AnalyzeRequest) =>
      this.request<ResumeAnalysisTypes.ResumeAnalysis>('/resume-analysis/analyze', {
        method: 'POST',
        body: JSON.stringify(data),
      }),
    extract: (data: ResumeAnalysisTypes.ExtractRequest) =>
      this.request<ResumeAnalysisTypes.ExtractResponse>('/resume-analysis/extract', {
        method: 'POST',
        body: JSON.stringify(data),
      }),
    compare: (data: ResumeAnalysisTypes.ResumeCompareRequest) =>
      this.request<ResumeAnalysisTypes.ResumeCompareResponse>(
        '/resume-analysis/compare',
        { method: 'POST', body: JSON.stringify(data) },
      ),
  };

  // ========================================================================
  // SCHEDULING SERVICE
  // ========================================================================

  scheduling = {
    health: () => this.request<HealthResponse>('/scheduling/health'),
    suggest: (data: SchedulingTypes.SuggestRequest) =>
      this.request<SchedulingTypes.SuggestResponse>('/scheduling/suggest', {
        method: 'POST',
        body: JSON.stringify(data),
      }),
    optimize: (data: SchedulingTypes.OptimizeRequest) =>
      this.request<SchedulingTypes.OptimizeResponse>('/scheduling/optimize', {
        method: 'POST',
        body: JSON.stringify(data),
      }),
    getAvailability: (interviewerId: string) =>
      this.request<SchedulingTypes.Availability>(
        `/scheduling/availability/${interviewerId}`,
      ),
    setAvailability: (data: SchedulingTypes.AvailabilitySetRequest) =>
      this.request<MessageResponse>('/scheduling/availability', {
        method: 'POST',
        body: JSON.stringify(data),
      }),
  };

  // ========================================================================
  // FRAUD DETECTION
  // ========================================================================

  fraud = {
    health: () => this.request<HealthResponse>('/fraud/health'),
    analyze: (data: FraudTypes.FraudAnalyzeRequest) =>
      this.request<FraudTypes.FraudAnalysis>('/fraud/analyze', {
        method: 'POST',
        body: JSON.stringify(data),
      }),
    getPatterns: () => this.request<FraudTypes.FraudPatternList>('/fraud/patterns'),
    listAnalyses: (params?: Record<string, string>) =>
      this.request<FraudTypes.FraudAnalysisList>('/fraud/analyses', { params }),
  };

  // ========================================================================
  // COMPLIANCE AUTOMATION
  // ========================================================================

  complianceAutomation = {
    health: () => this.request<HealthResponse>('/compliance-automation/health'),
    getStatus: () =>
      this.request<ComplianceAutomationTypes.ComplianceStatus>(
        '/compliance-automation/status',
      ),
    runAudit: (data?: ComplianceAutomationTypes.AuditRequest) =>
      this.request<ComplianceAutomationTypes.AuditResult>(
        '/compliance-automation/audit',
        { method: 'POST', body: JSON.stringify(data || {}) },
      ),
    getRetention: () =>
      this.request<ComplianceAutomationTypes.RetentionPolicy>(
        '/compliance-automation/retention',
      ),
    processGdpr: (data: ComplianceAutomationTypes.GdprRequest) =>
      this.request<ComplianceAutomationTypes.GdprResult>(
        '/compliance-automation/gdpr',
        { method: 'POST', body: JSON.stringify(data) },
      ),
    listAudits: () =>
      this.request<ComplianceAutomationTypes.AuditListResponse>(
        '/compliance-automation/audits',
      ),
  };

  // ========================================================================
  // AI EVALUATION SERVICE
  // ========================================================================

  aiEvaluation = {
    health: () => this.request<HealthResponse>('/ai-evaluation/health'),
    evaluate: (data: AiEvaluationTypes.EvaluationRequest) =>
      this.request<AiEvaluationTypes.Evaluation>('/ai-evaluation/evaluate', {
        method: 'POST',
        body: JSON.stringify(data),
      }),
    list: (params?: Record<string, string>) =>
      this.request<PaginatedResponse<AiEvaluationTypes.Evaluation>>(
        '/ai-evaluation/list',
        { params },
      ),
    explain: (evaluationId: string) =>
      this.request<AiEvaluationTypes.EvaluationExplanation>(
        `/ai-evaluation/${evaluationId}/explain`,
      ),
    submitFeedback: (evaluationId: string, data: AiEvaluationTypes.EvaluationFeedbackRequest) =>
      this.request<MessageResponse>(`/ai-evaluation/${evaluationId}/feedback`, {
        method: 'POST',
        body: JSON.stringify(data),
      }),
    getFeedback: (evaluationId: string) =>
      this.request<AiEvaluationTypes.EvaluationFeedback>(
        `/ai-evaluation/${evaluationId}/feedback`,
      ),
    compare: (data: AiEvaluationTypes.CompareRequest) =>
      this.request<AiEvaluationTypes.CompareResponse>('/ai-evaluation/compare', {
        method: 'POST',
        body: JSON.stringify(data),
      }),
    getBenchmarks: () =>
      this.request<AiEvaluationTypes.EvaluationBenchmark[]>(
        '/ai-evaluation/benchmarks',
      ),
  };

  // ========================================================================
  // ASSESSMENTS SERVICE
  // ========================================================================

  assessments = {
    health: () => this.request<HealthResponse>('/assessments/health'),
    list: (params?: Record<string, string>) =>
      this.request<AssessmentTypes.AssessmentListResponse>('/assessments/', { params }),
    get: (assessmentId: string) =>
      this.request<AssessmentTypes.AssessmentDetail>(`/assessments/${assessmentId}`),
    create: (data: AssessmentTypes.AssessmentCreateRequest) =>
      this.request<AssessmentTypes.AssessmentDetail>('/assessments/', {
        method: 'POST',
        body: JSON.stringify(data),
      }),
    update: (
      assessmentId: string,
      data: Partial<AssessmentTypes.AssessmentCreateRequest>
    ) =>
      this.request<AssessmentTypes.AssessmentDetail>(`/assessments/${assessmentId}`, {
        method: 'PUT',
        body: JSON.stringify(data),
      }),
    delete: (assessmentId: string) =>
      this.request<MessageResponse>(`/assessments/${assessmentId}`, { method: 'DELETE' }),
    send: (assessmentId: string) =>
      this.request<MessageResponse>(`/assessments/${assessmentId}/send`, {
        method: 'POST',
      }),
    start: (assessmentId: string) =>
      this.request<AssessmentTypes.AssessmentStartResponse>(
        `/assessments/${assessmentId}/start`,
        { method: 'POST' },
      ),
    saveAnswers: (
      assessmentId: string,
      data: AssessmentTypes.AssessmentAnswerBatch
    ) =>
      this.request<MessageResponse>(`/assessments/${assessmentId}/answers`, {
        method: 'PUT',
        body: JSON.stringify(data),
      }),
    submit: (
      assessmentId: string,
      data: AssessmentTypes.AssessmentAnswerBatch
    ) =>
      this.request<AssessmentTypes.AssessmentSubmitResponse>(
        `/assessments/${assessmentId}/submit`,
        { method: 'POST', body: JSON.stringify(data) },
      ),
    cancel: (assessmentId: string) =>
      this.request<MessageResponse>(`/assessments/${assessmentId}/cancel`, {
        method: 'POST',
      }),
  };

  // ========================================================================
  // TALENT INTELLIGENCE
  // ========================================================================

  talentIntelligence = {
    health: () => this.request<HealthResponse>('/talent-intelligence/health'),
    getMarketInsights: (params?: Record<string, string>) =>
      this.request<TalentIntelTypes.MarketInsights>('/talent-intelligence/market', {
        params,
      }),
    getCompetitorAnalysis: () =>
      this.request<TalentIntelTypes.CompetitorList>(
        '/talent-intelligence/competitors',
      ),
    getSalaryBenchmarks: (params?: Record<string, string>) =>
      this.request<TalentIntelTypes.SalaryBenchmark[]>(
        '/talent-intelligence/salary',
        { params },
      ),
    getTalentPool: (params?: Record<string, string>) =>
      this.request<TalentIntelTypes.TalentPool>('/talent-intelligence/pool', {
        params,
      }),
  };

  // ========================================================================
  // WORKFLOW AUTOMATION
  // ========================================================================

  workflowAutomation = {
    health: () => this.request<HealthResponse>('/workflow-automation/health'),
    listTemplates: () =>
      this.request<WorkflowAutomationTypes.TemplateList>(
        '/workflow-automation/templates',
      ),
    listAllTriggers: () =>
      this.request<WorkflowAutomationTypes.TriggerList>(
        '/workflow-automation/triggers',
      ),
    createTrigger: (data: WorkflowAutomationTypes.TriggerCreateRequest) =>
      this.request<WorkflowAutomationTypes.Trigger>(
        '/workflow-automation/triggers',
        { method: 'POST', body: JSON.stringify(data) },
      ),
    listAllExecutions: (params?: Record<string, string>) =>
      this.request<WorkflowAutomationTypes.ExecutionListResponse>(
        '/workflow-automation/executions',
        { params },
      ),
    listExecutionsByWorkflow: (workflowId: string) =>
      this.request<WorkflowAutomationTypes.ExecutionListResponse>(
        `/workflow-automation/executions/${workflowId}`,
      ),
  };

  // ========================================================================
  // INNOVATIONS
  // ========================================================================

  innovations = {
    health: () => this.request<HealthResponse>('/innovations/health'),
    detectBias: (data: InnovationsTypes.BiasDetectionRequest) =>
      this.request<InnovationsTypes.BiasDetectionResult>(
        '/innovations/bias-detection',
        { method: 'POST', body: JSON.stringify(data) },
      ),
    predictSuccess: (data: InnovationsTypes.PredictSuccessRequest) =>
      this.request<InnovationsTypes.SuccessPrediction>(
        '/innovations/predict-success',
        { method: 'POST', body: JSON.stringify(data) },
      ),
    smartSchedule: (data: InnovationsTypes.SmartScheduleRequest) =>
      this.request<InnovationsTypes.SmartScheduleResponse>(
        '/innovations/smart-schedule',
        { method: 'POST', body: JSON.stringify(data) },
      ),
    skillsGap: (data: InnovationsTypes.SkillsGapRequest) =>
      this.request<InnovationsTypes.SkillsGap>('/innovations/skills-gap', {
        method: 'POST',
        body: JSON.stringify(data),
      }),
    diversityReport: (params?: Record<string, string>) =>
      this.request<InnovationsTypes.DiversityReport>(
        '/innovations/diversity-report',
        { params },
      ),
    diversity: (params?: Record<string, string>) =>
      this.request<InnovationsTypes.DiversityReport>('/innovations/diversity', {
        params,
      }),
    videoAnalysis: (data: InnovationsTypes.VideoAnalysisRequest) =>
      this.request<InnovationsTypes.VideoAnalysisResult>(
        '/innovations/video-analysis',
        { method: 'POST', body: JSON.stringify(data) },
      ),
    experiencePrediction: (data: InnovationsTypes.ExperiencePredictionRequest) =>
      this.request<InnovationsTypes.ExperiencePrediction>(
        '/innovations/experience-prediction',
        { method: 'POST', body: JSON.stringify(data) },
      ),
    recruiterAssist: (data: InnovationsTypes.RecruiterAssistRequest) =>
      this.request<InnovationsTypes.RecruiterAssistResponse>(
        '/innovations/recruiter-assist',
        { method: 'POST', body: JSON.stringify(data) },
      ),
    getCandidateExperience: (candidateId: string) =>
      this.request<InnovationsTypes.CandidateExperienceReport>(
        `/innovations/candidate-experience/${candidateId}`,
      ),
  };

  // ========================================================================
  // REFERRALS SERVICE
  // ========================================================================

  referrals = {
    health: () => this.request<HealthResponse>('/referrals/health'),
    getProgramConfig: () =>
      this.request<ReferralTypes.ReferralProgramConfig>('/referrals/program'),
    updateProgramConfig: (data: ReferralTypes.ReferralProgramConfigUpdateRequest) =>
      this.request<ReferralTypes.ReferralProgramConfig>('/referrals/program', {
        method: 'PUT',
        body: JSON.stringify(data),
      }),
    list: (params?: Record<string, string>) =>
      this.request<ReferralTypes.ReferralListResponse>('/referrals/', { params }),
    get: (referralId: string) =>
      this.request<ReferralTypes.Referral>(`/referrals/${referralId}`),
    create: (data: ReferralTypes.ReferralCreateRequest) =>
      this.request<ReferralTypes.Referral>('/referrals/', {
        method: 'POST',
        body: JSON.stringify(data),
      }),
    update: (referralId: string, data: ReferralTypes.ReferralUpdateRequest) =>
      this.request<ReferralTypes.Referral>(`/referrals/${referralId}`, {
        method: 'PUT',
        body: JSON.stringify(data),
      }),
    delete: (referralId: string) =>
      this.request<MessageResponse>(`/referrals/${referralId}`, { method: 'DELETE' }),
    getStats: () =>
      this.request<ReferralTypes.ReferralStats>('/referrals/stats'),
    export: (data: ReferralTypes.ReferralExportRequest) =>
      this.request<{ url: string; data?: string }>('/referrals/export', {
        method: 'POST',
        body: JSON.stringify(data),
      }),
  };

  // ========================================================================
  // REVIEWS SERVICE (Performance Reviews)
  // ========================================================================

  reviews = {
    health: () => this.request<HealthResponse>('/reviews/health'),

    // Cycles
    listCycles: (params?: Record<string, string>) =>
      this.request<PaginatedResponse<ReviewTypes.ReviewCycle>>('/reviews/cycles', { params }),
    getCycle: (cycleId: string) => this.request<ReviewTypes.ReviewCycle>(`/reviews/cycles/${cycleId}`),
    createCycle: (data: ReviewTypes.ReviewCycleCreateRequest) =>
      this.request<ReviewTypes.ReviewCycle>('/reviews/cycles', { method: 'POST', body: JSON.stringify(data) }),
    updateCycle: (cycleId: string, data: ReviewTypes.ReviewCycleUpdateRequest) =>
      this.request<ReviewTypes.ReviewCycle>(`/reviews/cycles/${cycleId}`, { method: 'PUT', body: JSON.stringify(data) }),
    deleteCycle: (cycleId: string) => this.request<MessageResponse>(`/reviews/cycles/${cycleId}`, { method: 'DELETE' }),
    getCycleQuestions: (cycleId: string) => this.request<ReviewTypes.ReviewQuestion[]>(`/reviews/cycles/${cycleId}/questions`),
    createCycleQuestion: (cycleId: string, data: ReviewTypes.ReviewQuestionCreateRequest) =>
      this.request<ReviewTypes.ReviewQuestion>(`/reviews/cycles/${cycleId}/questions`, { method: 'POST', body: JSON.stringify(data) }),

    // Reviews
    list: (params?: Record<string, string>) =>
      this.request<ReviewTypes.ReviewListResponse>('/reviews/', { params }),
    get: (reviewId: string) => this.request<ReviewTypes.Review>(`/reviews/${reviewId}`),
    create: (data: ReviewTypes.ReviewCreateRequest) =>
      this.request<ReviewTypes.Review>('/reviews/', { method: 'POST', body: JSON.stringify(data) }),
    update: (reviewId: string, data: ReviewTypes.ReviewUpdateRequest) =>
      this.request<ReviewTypes.Review>(`/reviews/${reviewId}`, { method: 'PUT', body: JSON.stringify(data) }),
    submit: (reviewId: string, data: ReviewTypes.ReviewSubmitRequest) =>
      this.request<ReviewTypes.Review>(`/reviews/${reviewId}/submit`, { method: 'POST', body: JSON.stringify(data) }),
    delete: (reviewId: string) => this.request<MessageResponse>(`/reviews/${reviewId}`, { method: 'DELETE' }),
  };

  // ========================================================================
  // OFFERS SERVICE
  // ========================================================================

  offers = {
    health: () => this.request<HealthResponse>('/offers/health'),
    list: (params?: Record<string, string>) =>
      this.request<OfferTypes.OfferListResponse>('/offers/', { params }),
    get: (offerId: string) =>
      this.request<OfferTypes.Offer>(`/offers/${offerId}`),
    create: (data: OfferTypes.OfferCreateRequest) =>
      this.request<OfferTypes.Offer>('/offers/', {
        method: 'POST',
        body: JSON.stringify(data),
      }),
    update: (offerId: string, data: OfferTypes.OfferUpdateRequest) =>
      this.request<OfferTypes.Offer>(`/offers/${offerId}`, {
        method: 'PUT',
        body: JSON.stringify(data),
      }),
    delete: (offerId: string) =>
      this.request<MessageResponse>(`/offers/${offerId}`, { method: 'DELETE' }),
    send: (offerId: string) =>
      this.request<OfferTypes.Offer>(`/offers/${offerId}/send`, {
        method: 'POST',
      }),
    accept: (offerId: string) =>
      this.request<OfferTypes.Offer>(`/offers/${offerId}/accept`, {
        method: 'POST',
      }),
    decline: (offerId: string, reason?: string) =>
      this.request<OfferTypes.Offer>(`/offers/${offerId}/decline`, {
        method: 'POST',
        body: JSON.stringify({ reason }),
      }),
    sign: (offerId: string, data: OfferTypes.SignatureRequest) =>
      this.request<OfferTypes.Offer>(`/offers/${offerId}/sign`, {
        method: 'POST',
        body: JSON.stringify(data),
      }),
    getTimeline: (offerId: string) =>
      this.request<OfferTypes.OfferTimelineResponse>(`/offers/${offerId}/timeline`),
    listTemplates: () =>
      this.request<OfferTypes.OfferTemplateListResponse>('/offers/templates'),
    getTemplate: (templateId: string) =>
      this.request<OfferTypes.OfferTemplate>(`/offers/templates/${templateId}`),
  };

  // ========================================================================
  // LEGACY FLAT METHODS (backward compat with existing stores/pages)
  // ========================================================================

  /** @deprecated use `api.auth.login()` */
  async login(email: string, password: string) {
    return this.auth.login(email, password);
  }
  /** @deprecated use `api.auth.register()` */
  async register(email: string, fullName: string, password: string) {
    return this.auth.register({ email, full_name: fullName, password });
  }
  /** @deprecated use `api.auth.logout()` */
  async logout() {
    return this.auth.logout();
  }

  /** @deprecated use `api.sso.listProviders()` */
  async getSSOProviders() {
    return this.sso.listProviders();
  }
  /** @deprecated use `api.sso.getAuthorizeUrl()` */
  async getSSOAuthorizeUrl(provider: string, redirectUri: string) {
    return this.sso.getAuthorizeUrl(provider, redirectUri);
  }
  /** @deprecated use `api.sso.callback()` */
  async ssoLogin(provider: string, code: string, redirectUri: string) {
    return this.sso.callback(provider, { provider, code, redirect_uri: redirectUri });
  }

  /** @deprecated use `api.candidates.list()` */
  async listCandidates(params?: Record<string, string>) {
    return this.candidates.list(params);
  }
  /** @deprecated use `api.candidates.get()` */
  async getCandidate(id: string) {
    return this.candidates.get(id);
  }
  /** @deprecated use `api.candidates.create()` */
  async createCandidate(data: any) {
    return this.candidates.create(data);
  }
  /** @deprecated use `api.candidates.update()` */
  async updateCandidate(id: string, data: any) {
    return this.candidates.update(id, data);
  }
  /** @deprecated use `api.candidates.enrich()` */
  async enrichCandidate(id: string) {
    return this.candidates.enrich(id);
  }
  /** @deprecated use `api.candidates.match()` */
  async matchCandidate(id: string) {
    return this.candidates.match(id);
  }

  /** @deprecated use `api.jobs.list()` */
  async listJobs(params?: Record<string, string>) {
    return this.jobs.list(params);
  }
  /** @deprecated use `api.jobs.get()` */
  async getJob(id: string) {
    return this.jobs.get(id);
  }
  /** @deprecated use `api.jobs.create()` */
  async createJob(data: any) {
    return this.jobs.create(data);
  }

  /** @deprecated use `api.interviews.list()` */
  async listInterviews(params?: Record<string, string>) {
    return this.interviews.list(params);
  }
  /** @deprecated use `api.interviews.create()` */
  async createInterview(data: any) {
    return this.interviews.create(data);
  }
  /** @deprecated use `api.interviews.start()` */
  async startInterview(id: string) {
    return this.interviews.start(id);
  }
  /** @deprecated use `api.interviews.complete()` */
  async completeInterview(id: string) {
    return this.interviews.complete(id);
  }

  /** @deprecated use `api.ppe.createSession()` */
  async createPPESession(data: any) {
    return this.ppe.createSession(data);
  }
  /** @deprecated use `api.ppe.getSession()` */
  async getPPESession(id: string) {
    return this.ppe.getSession(id);
  }
  /** @deprecated use `api.ppe.executeCode()` */
  async submitPPCode(sessionId: string, data: { code: string; language: string }) {
    return this.ppe.executeCode(sessionId, data);
  }
  /** @deprecated use `api.ppe.requestHint()` */
  async requestHint(sessionId: string) {
    return this.ppe.requestHint(sessionId);
  }
  /** @deprecated use `api.ppe.listProblems()` */
  async listPPEProblems() {
    return this.ppe.listProblems();
  }

  /** @deprecated use `api.ai.listAgents()` */
  async listAIAgents() {
    return this.ai.listAgents();
  }
  /** @deprecated use `api.ai.orchestrate()` */
  async orchestrate(data: any) {
    return this.ai.orchestrate(data);
  }

  /** @deprecated use `api.analytics.getDashboard()` */
  async getDashboard(timeRange: string = '7d') {
    return this.analytics.getDashboard(timeRange);
  }
  /** @deprecated use `api.analytics.getPipeline()` */
  async getPipelineAnalytics() {
    return this.analytics.getPipeline();
  }
  /** @deprecated use `api.analytics.getAiPerformance()` */
  async getAIPerformance() {
    return this.analytics.getAiPerformance();
  }

  /** @deprecated use `api.workflows.list()` */
  async listWorkflows() {
    return this.workflows.list();
  }
  /** @deprecated use `api.workflows.create()` */
  async createWorkflow(data: any) {
    return this.workflows.create(data);
  }

  /** @deprecated use `api.notifications.list()` */
  async listNotifications() {
    return this.notifications.list();
  }
  /** @deprecated use `api.notifications.markRead()` */
  async markNotificationRead(notificationId: string) {
    return this.notifications.markRead(notificationId);
  }
  /** @deprecated use `api.notifications.markAllRead()` */
  async markAllNotificationsRead() {
    return this.notifications.markAllRead();
  }

  /** @deprecated use `api.compliance.getStatus()` */
  async getComplianceStatus() {
    return this.compliance.getStatus();
  }

  /** @deprecated use `api.billing.getSubscriptionLegacy()` */
  async getSubscription() {
    return this.billing.getSubscriptionLegacy();
  }
  /** @deprecated use `api.billing.listInvoicesLegacy()` */
  async listInvoices() {
    return this.billing.listInvoicesLegacy();
  }
  /** @deprecated use `api.billing.getUsageLegacy()` */
  async getUsage() {
    return this.billing.getUsageLegacy();
  }

  /** @deprecated use `api.auth.getMe()` */
  async me() {
    return this.auth.getMe();
  }
  /** @deprecated use `api.users.update()` */
  async updateUser(id: string, data: any) {
    return this.users.update(id, data);
  }
  /** @deprecated use `api.auth.updateMyProfile()` */
  async updateMyProfile(data: any) {
    return this.auth.updateMyProfile(data);
  }
  /** @deprecated use `api.auth.changePassword()` */
  async changePassword(data: { current_password: string; new_password: string }) {
    return this.auth.changePassword(data);
  }
  /** @deprecated use `api.auth.enableMfa()` */
  async enableMFA() {
    return this.auth.enableMfa({} as any);
  }
  /** @deprecated use `api.notifications.getPreferences()` */
  async getNotificationPreferences() {
    return this.notifications.getPreferences();
  }
  /** @deprecated use `api.notifications.updatePreferences()` */
  async updateNotificationPreferences(data: any) {
    return this.notifications.updatePreferences(data);
  }

  /** @deprecated use `api.workflows.activate()` */
  async activateWorkflow(id: string) {
    return this.workflows.activate(id);
  }
  /** @deprecated use `api.workflows.deactivate()` */
  async deactivateWorkflow(id: string) {
    return this.workflows.deactivate(id);
  }
  /** @deprecated use `api.workflows.delete()` */
  async deleteWorkflow(id: string) {
    return this.workflows.delete(id);
  }
  /** @deprecated use `api.workflows.trigger()` */
  async triggerWorkflow(id: string, data?: any) {
    return this.workflows.trigger(id, data);
  }

  /** @deprecated use `api.search.searchCandidates()` */
  async searchCandidates(query: string) {
    return this.search.searchCandidates({ query });
  }

  /** @deprecated use `api.innovations.detectBias()` */
  async detectBias(text: string) {
    return this.innovations.detectBias({ text });
  }
  /** @deprecated use `api.innovations.predictSuccess()` */
  async predictSuccess(candidateId: string, jobId: string) {
    return this.innovations.predictSuccess({ candidate_id: candidateId, job_id: jobId });
  }

  /** @deprecated use `api.activity.list()` */
  async listActivityFeed(filters?: ActivityTypes.ActivityFilter) {
    return this.activity.list(filters);
  }
  /** @deprecated use `api.activity.getTypes()` */
  async getActivityTypes() {
    return this.activity.getTypes();
  }
}

class APIError extends Error {
  constructor(
    message: string,
    public status: number,
    /** Machine-readable code from the API, e.g. "capability_withheld". */
    public code?: string,
    /** The capability the API refuses to serve, when it says so. */
    public capability?: string,
  ) {
    super(message);
    this.name = 'APIError';
  }
}

/**
 * The API answers 501 with `capability_withheld` when it has no real result.
 * A screen must say "not available yet", not show zeroes or an error code.
 */
export function isWithheld(error: unknown): boolean {
  return error instanceof APIError && (error.status === 501 || error.code === 'capability_withheld');
}

export const api = new APIClient();
export { APIError };
export type { APIClient };

export type ContactIntent = 'pilot' | 'product' | 'privacy' | 'security' | 'other';
