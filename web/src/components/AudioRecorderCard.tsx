"use client";

import { useEffect, useRef, useState } from "react";
import { Loader2, Mic, Sparkles, Square, Upload } from "lucide-react";
import {
  downsampleBuffer,
  encodeWavPcm16,
  mergeFloat32Chunks,
} from "@/lib/audio/wavEncoder";

interface AudioRecorderCardProps {
  onSubmitAudio: (blob: Blob, fileName: string) => Promise<void>;
  isSubmitting: boolean;
}

export function AudioRecorderCard({
  onSubmitAudio,
  isSubmitting,
}: AudioRecorderCardProps) {
  const [isRecording, setIsRecording] = useState(false);
  const [elapsedSec, setElapsedSec] = useState(0);
  const [audioBlob, setAudioBlob] = useState<Blob | null>(null);
  const [fileName, setFileName] = useState<string>("recording.wav");
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const [micError, setMicError] = useState<string | null>(null);

  const audioCtxRef = useRef<AudioContext | null>(null);
  const streamRef = useRef<MediaStream | null>(null);
  const processorRef = useRef<ScriptProcessorNode | null>(null);
  const chunksRef = useRef<Float32Array[]>([]);
  const sampleRateRef = useRef<number>(48000);
  const timerRef = useRef<ReturnType<typeof setInterval> | null>(null);

  useEffect(() => {
    return () => {
      if (previewUrl) URL.revokeObjectURL(previewUrl);
      if (timerRef.current) clearInterval(timerRef.current);
      streamRef.current?.getTracks().forEach((t) => t.stop());
      audioCtxRef.current?.close().catch(() => {});
    };
  }, [previewUrl]);

  function setPreparedAudio(blob: Blob, name: string) {
    if (previewUrl) URL.revokeObjectURL(previewUrl);
    setAudioBlob(blob);
    setFileName(name);
    setPreviewUrl(URL.createObjectURL(blob));
  }

  async function startRecording() {
    setMicError(null);
    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        audio: {
          channelCount: 1,
          echoCancellation: true,
          noiseSuppression: true,
        },
      });
      const AudioCtx =
        window.AudioContext ||
        (window as unknown as { webkitAudioContext: typeof AudioContext })
          .webkitAudioContext;
      const ctx = new AudioCtx();
      sampleRateRef.current = ctx.sampleRate;
      const source = ctx.createMediaStreamSource(stream);
      const processor = ctx.createScriptProcessor(4096, 1, 1);

      chunksRef.current = [];
      processor.onaudioprocess = (ev) => {
        const input = ev.inputBuffer.getChannelData(0);
        chunksRef.current.push(new Float32Array(input));
      };

      source.connect(processor);
      processor.connect(ctx.destination);

      streamRef.current = stream;
      audioCtxRef.current = ctx;
      processorRef.current = processor;

      setElapsedSec(0);
      setIsRecording(true);
      timerRef.current = setInterval(() => {
        setElapsedSec((prev) => prev + 1);
      }, 1000);
    } catch (err) {
      setMicError(
        err instanceof Error
          ? `Không thể mở Micro: ${err.message}. Hãy kiểm tra quyền truy cập Micro trên trình duyệt.`
          : "Không thể truy cập Micro."
      );
    }
  }

  function stopRecording() {
    if (timerRef.current) {
      clearInterval(timerRef.current);
      timerRef.current = null;
    }
    processorRef.current?.disconnect();
    streamRef.current?.getTracks().forEach((t) => t.stop());
    audioCtxRef.current?.close().catch(() => {});

    const merged = mergeFloat32Chunks(chunksRef.current);
    const downsampled = downsampleBuffer(merged, sampleRateRef.current, 16000);
    const wavBlob = encodeWavPcm16(downsampled, 16000);
    setPreparedAudio(wavBlob, `speaking_${Date.now()}.wav`);
    setIsRecording(false);
  }

  function handleFileChange(e: React.ChangeEvent<HTMLInputElement>) {
    setMicError(null);
    const file = e.target.files?.[0];
    if (!file) return;
    if (file.size > 10 * 1024 * 1024) {
      setMicError("File vượt quá giới hạn 10 MB.");
      return;
    }
    setPreparedAudio(file, file.name);
  }

  const mm = String(Math.floor(elapsedSec / 60)).padStart(2, "0");
  const ss = String(elapsedSec % 60).padStart(2, "0");

  return (
    <div className="space-y-4 rounded-2xl border border-slate-200 bg-slate-50/70 p-4">
      <div className="grid gap-3 sm:grid-cols-2">
        <div className="flex flex-col items-center justify-center rounded-2xl border border-slate-200 bg-white p-4 text-center">
          <button
            type="button"
            disabled={isSubmitting}
            onClick={isRecording ? stopRecording : startRecording}
            className={`inline-flex items-center gap-2 rounded-2xl px-5 py-3 text-sm font-bold text-white shadow-sm transition disabled:opacity-50 ${
              isRecording
                ? "animate-pulse bg-rose-600 hover:bg-rose-700"
                : "bg-indigo-600 hover:bg-indigo-700"
            }`}
          >
            {isRecording ? (
              <>
                <Square className="h-4 w-4" />
                <span>Dừng ghi âm ({mm}:{ss})</span>
              </>
            ) : (
              <>
                <Mic className="h-4 w-4" />
                <span>Ghi âm bằng Micro</span>
              </>
            )}
          </button>
          <p className="mt-2 text-[11px] text-slate-500">
            Chuẩn WAV 16 kHz Mono PCM_16 • Hỗ trợ bài nói dài &gt;10s (VAD
            Chunking)
          </p>
        </div>

        <label className="flex cursor-pointer flex-col items-center justify-center rounded-2xl border border-dashed border-slate-300 bg-white p-4 text-center transition hover:border-indigo-400 hover:bg-indigo-50/40">
          <Upload className="h-5 w-5 text-indigo-600" />
          <span className="mt-1.5 text-sm font-bold text-slate-700">
            Tải file âm thanh có sẵn
          </span>
          <span className="mt-1 text-[11px] text-slate-500">
            .wav, .mp3, .ogg, .webm (tối đa 10 MB)
          </span>
          <input
            type="file"
            accept="audio/*,.wav,.mp3,.ogg,.webm"
            onChange={handleFileChange}
            className="hidden"
          />
        </label>
      </div>

      {micError && (
        <div className="rounded-xl border border-rose-200 bg-rose-50 px-3.5 py-2.5 text-xs font-medium text-rose-700">
          {micError}
        </div>
      )}

      {previewUrl && audioBlob && (
        <div className="flex flex-col items-center gap-3 rounded-2xl border border-indigo-100 bg-indigo-50/60 p-3.5 sm:flex-row">
          <audio controls src={previewUrl} className="h-10 w-full sm:flex-1" />
          <button
            type="button"
            disabled={isSubmitting}
            onClick={() => onSubmitAudio(audioBlob, fileName)}
            className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-indigo-600 to-teal-500 px-5 py-2.5 text-sm font-bold text-white shadow-sm transition hover:from-indigo-700 hover:to-teal-600 disabled:opacity-60 sm:w-auto"
          >
            {isSubmitting ? (
              <>
                <Loader2 className="h-4 w-4 animate-spin" />
                <span>Đang chấm phát âm...</span>
              </>
            ) : (
              <>
                <Sparkles className="h-4 w-4" />
                <span>Chấm điểm AI</span>
              </>
            )}
          </button>
        </div>
      )}
    </div>
  );
}
