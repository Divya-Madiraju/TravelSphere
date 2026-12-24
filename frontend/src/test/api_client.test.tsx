import { beforeEach, describe, expect, it, vi } from 'vitest';
import { ApiError, apiRequest, clearTokens, getAccessToken, setTokens } from '../api/client';

describe('API client & token storage', () => {
  beforeEach(() => {
    localStorage.clear();
    vi.restoreAllMocks();
  });

  it('stores and clears access/refresh tokens', () => {
    setTokens('acc-1', 'ref-1');
    expect(getAccessToken()).toBe('acc-1');
    clearTokens();
    expect(getAccessToken()).toBeNull();
  });

  it('attaches Bearer Authorization header and parses JSON response', async () => {
    setTokens('jwt-abc', 'ref-xyz');
    const spy = vi.spyOn(globalThis, 'fetch').mockResolvedValue(
      new Response(JSON.stringify({ status: 'ok' }), { status: 200, headers: { 'Content-Type': 'application/json' } })
    );
    const data = await apiRequest<{ status: string }>('/meta');
    expect(data.status).toBe('ok');
    expect(spy).toHaveBeenCalledTimes(1);
    const callInit = spy.mock.calls[0][1] as RequestInit;
    expect((callInit.headers as Record<string, string>).Authorization).toBe('Bearer jwt-abc');
  });

  it('throws structured ApiError on non-2xx responses', async () => {
    vi.spyOn(globalThis, 'fetch').mockResolvedValue(
      new Response(JSON.stringify({ error: { code: 'FORBIDDEN', message: 'Access denied' } }), { status: 403 })
    );
    await expect(apiRequest('/analytics/executive')).rejects.toBeInstanceOf(ApiError);
  });
});
