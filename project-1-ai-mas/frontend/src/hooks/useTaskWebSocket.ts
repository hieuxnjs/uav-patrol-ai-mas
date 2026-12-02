import { useEffect, useState } from "react";
import type { TaskEvent } from "../types";

export function useTaskWebSocket(taskId: string | null, onEvent: () => void) {
  const [events, setEvents] = useState<TaskEvent[]>([]);
  const [connected, setConnected] = useState(false);

  useEffect(() => {
    if (!taskId) return;
    const protocol = window.location.protocol === "https:" ? "wss" : "ws";
    const ws = new WebSocket(`${protocol}://${window.location.host}/ws/tasks/${taskId}`);

    ws.onopen = () => setConnected(true);
    ws.onclose = () => setConnected(false);
    ws.onmessage = (msg) => {
      try {
        const parsed = JSON.parse(msg.data) as TaskEvent;
        setEvents((prev) => [...prev, parsed]);
        onEvent();
      } catch {
        // ignore malformed event frames
      }
    };

    return () => {
      ws.close();
    };
  }, [taskId]);

  return { events, connected };
}
