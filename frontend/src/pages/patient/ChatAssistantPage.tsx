import { FormEvent, useMemo, useState } from "react";
import { toast } from "sonner";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { useChatHistory, useSendChatMessage } from "@/hooks/useChat";
import { useMyProfile } from "@/hooks/usePatients";
import { cn } from "@/lib/utils";

interface LocalMessage {
  role: "user" | "assistant";
  message: string;
  timestamp: string;
}

export default function ChatAssistantPage() {
  const profile = useMyProfile();
  const history = useChatHistory(profile.data?.id ?? "", Boolean(profile.data?.id));
  const sendMessage = useSendChatMessage();

  const [prompt, setPrompt] = useState("");
  const [localMessages, setLocalMessages] = useState<LocalMessage[]>([]);

  const allMessages = useMemo(() => {
    const serverMessages = history.data ?? [];
    return [...serverMessages, ...localMessages].sort(
      (a, b) => new Date(a.timestamp).getTime() - new Date(b.timestamp).getTime()
    );
  }, [history.data, localMessages]);

  const onSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (!prompt.trim() || !profile.data) return;

    const outgoing: LocalMessage = {
      role: "user",
      message: prompt,
      timestamp: new Date().toISOString(),
    };
    setLocalMessages((prev) => [...prev, outgoing]);

    try {
      const response = await sendMessage.mutateAsync({
        patient_id: profile.data.id,
        message: prompt,
        context: "general",
      });

      setLocalMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          message: response.reply,
          timestamp: new Date().toISOString(),
        },
      ]);
      setPrompt("");
    } catch (error) {
      toast.error(error instanceof Error ? error.message : "Message failed");
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold text-text-primary">AI Care Assistant</h1>
        <p className="mt-1 text-sm text-text-muted">Contextual chat grounded in your profile, risk trend, and recommendations.</p>
      </div>

      <Card className="h-[72vh]">
        <CardHeader>
          <CardTitle>Conversation</CardTitle>
          <CardDescription>Ask about risk drivers, intervention priorities, or simulation outcomes.</CardDescription>
        </CardHeader>
        <CardContent className="flex h-[calc(72vh-7.2rem)] flex-col gap-3">
          <div className="fancy-scrollbar flex-1 space-y-3 overflow-y-auto rounded-xl border border-border-subtle bg-bg-elevated p-4">
            {allMessages.length === 0 ? (
              <p className="text-sm text-text-muted">Start by asking: "What is my top risk factor and what should I do first?"</p>
            ) : null}
            {allMessages.map((msg, idx) => (
              <div
                key={`${msg.timestamp}-${idx}`}
                className={cn(
                  "max-w-[86%] rounded-2xl px-4 py-2 text-sm",
                  msg.role === "assistant"
                    ? "bg-bg-card text-text-primary"
                    : "ml-auto bg-accent-primary text-white"
                )}
              >
                <p>{msg.message}</p>
                <p className={cn("mt-1 text-[10px]", msg.role === "assistant" ? "text-text-muted" : "text-white/70") }>
                  {new Date(msg.timestamp).toLocaleTimeString()}
                </p>
              </div>
            ))}
          </div>

          <form className="grid grid-cols-[1fr,auto] gap-2" onSubmit={onSubmit}>
            <Input
              value={prompt}
              onChange={(event) => setPrompt(event.target.value)}
              placeholder="Ask your cardiovascular assistant..."
            />
            <Button type="submit" disabled={sendMessage.isPending || !profile.data}>
              Send
            </Button>
          </form>
        </CardContent>
      </Card>
    </div>
  );
}
