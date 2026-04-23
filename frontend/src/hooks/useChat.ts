import { useMutation, useQuery } from "@tanstack/react-query";

import { chatApi } from "@/api/chat.api";
import { queryKeys } from "@/hooks/queryKeys";

export function useChatHistory(patientId: string, enabled = true) {
  return useQuery({
    queryKey: queryKeys.chatHistory(patientId),
    queryFn: () => chatApi.history(patientId),
    enabled: enabled && !!patientId,
  });
}

export function useSendChatMessage() {
  return useMutation({
    mutationFn: chatApi.message,
  });
}
