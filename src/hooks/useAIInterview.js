import { useCallback, useEffect, useRef, useState } from 'react';
import api from '../api/api';

const POLL_INTERVAL_MS = 2000;
const REPORT_TIMEOUT_MS = 45000;

export const useAIInterview = () => {
    const [sessionId, setSessionId] = useState(null);
    const [conversationUrl, setConversationUrl] = useState(null);
    const [status, setStatus] = useState('idle');
    const [error, setError] = useState(null);
    const [report, setReport] = useState(null);
    const [transcript, setTranscript] = useState([]);
    const [isStarting, setIsStarting] = useState(false);
    const [isEnding, setIsEnding] = useState(false);

    const pollTimeoutRef = useRef(null);

    const clearPendingPoll = useCallback(() => {
        if (pollTimeoutRef.current) {
            window.clearTimeout(pollTimeoutRef.current);
            pollTimeoutRef.current = null;
        }
    }, []);

    const applySessionPayload = useCallback((payload) => {
        if (!payload) {
            return;
        }

        if (payload.session_id) {
            setSessionId(payload.session_id);
        }

        setConversationUrl(payload.embed_url || payload.conversation_url || null);
        setStatus(payload.status || 'idle');
        setError(payload.last_error || null);

        if (payload.report_ready && payload.report) {
            setReport(payload.report);
        }
    }, []);

    const fetchTranscript = useCallback(async (targetSessionId = sessionId) => {
        if (!targetSessionId) {
            return [];
        }

        const response = await api.get(`/interview/${targetSessionId}/transcript/`);
        setTranscript(response.data.entries || []);
        if (response.data.report) {
            setReport(response.data.report);
        }
        return response.data.entries || [];
    }, [sessionId]);

    const refreshSession = useCallback(async (targetSessionId = sessionId) => {
        if (!targetSessionId) {
            return null;
        }

        const response = await api.get(`/interview/${targetSessionId}/status/`);
        applySessionPayload(response.data);

        if (response.data.transcript_ready) {
            try {
                await fetchTranscript(targetSessionId);
            } catch (transcriptError) {
                console.error('Transcript refresh failed:', transcriptError);
            }
        }

        return response.data;
    }, [applySessionPayload, fetchTranscript, sessionId]);

    const waitForReport = useCallback(async (targetSessionId) => {
        const deadline = Date.now() + REPORT_TIMEOUT_MS;
        let latestPayload = null;

        while (Date.now() < deadline) {
            latestPayload = await refreshSession(targetSessionId);
            if (latestPayload?.report_ready && latestPayload?.status === 'completed') {
                return latestPayload;
            }

            await new Promise((resolve) => {
                pollTimeoutRef.current = window.setTimeout(resolve, POLL_INTERVAL_MS);
            });
        }

        return latestPayload;
    }, [refreshSession]);

    const startAISession = useCallback(async ({
        topic,
        level,
        resume,
        durationMinutes,
        audioOnly = false,
    }) => {
        clearPendingPoll();
        setIsStarting(true);
        setError(null);
        setReport(null);
        setTranscript([]);
        setStatus('starting');

        try {
            const formData = new FormData();
            formData.append('skill_topic', topic);
            formData.append('level', level);
            formData.append('audio_only', String(audioOnly));

            if (durationMinutes) {
                formData.append('duration_minutes', String(durationMinutes));
            }

            if (resume) {
                formData.append('cv_file', resume);
            }

            const response = await api.post('/interview/start/', formData);
            applySessionPayload(response.data);
            return response.data;
        } catch (requestError) {
            const nextError = requestError.response?.data?.error || requestError.message || 'Unable to start interview';
            setError(nextError);
            setStatus('error');
            throw requestError;
        } finally {
            setIsStarting(false);
        }
    }, [applySessionPayload, clearPendingPoll]);

    const endAISession = useCallback(async ({
        awaitReport = true,
        fetchFinalArtifacts = true,
    } = {}) => {
        if (!sessionId) {
            return null;
        }

        clearPendingPoll();
        setIsEnding(true);
        setError(null);

        try {
            const response = await api.post(`/interview/${sessionId}/end/`, {
                await_report: awaitReport,
            });
            applySessionPayload(response.data);

            let finalPayload = response.data;
            if (
                awaitReport &&
                (response.status === 202 || response.data?.status === 'processing') &&
                !response.data?.report_ready
            ) {
                finalPayload = await waitForReport(sessionId) || response.data;
            }

            if (fetchFinalArtifacts && (finalPayload?.transcript_ready || finalPayload?.report_ready)) {
                try {
                    await fetchTranscript(sessionId);
                } catch (transcriptError) {
                    console.error('Failed to fetch final transcript:', transcriptError);
                }
            }

            return finalPayload;
        } catch (requestError) {
            const nextError = requestError.response?.data?.error || requestError.message || 'Unable to end interview';
            setError(nextError);
            setStatus('error');
            throw requestError;
        } finally {
            setIsEnding(false);
        }
    }, [applySessionPayload, clearPendingPoll, fetchTranscript, sessionId, waitForReport]);

    const resetSession = useCallback(() => {
        clearPendingPoll();
        setSessionId(null);
        setConversationUrl(null);
        setStatus('idle');
        setError(null);
        setReport(null);
        setTranscript([]);
        setIsStarting(false);
        setIsEnding(false);
    }, [clearPendingPoll]);

    useEffect(() => {
        return () => {
            clearPendingPoll();
        };
    }, [clearPendingPoll]);

    return {
        sessionId,
        conversationUrl,
        status,
        error,
        report,
        transcript,
        isStarting,
        isEnding,
        startAISession,
        endAISession,
        refreshSession,
        resetSession,
    };
};
