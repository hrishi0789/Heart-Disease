import path from "node:path";
import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
export default defineConfig({
    plugins: [react()],
    resolve: {
        alias: {
            "@": path.resolve(__dirname, "./src"),
        },
    },
    build: {
        rollupOptions: {
            output: {
                manualChunks: {
                    "react-vendor": ["react", "react-dom", "react-router-dom"],
                    "query-vendor": ["@tanstack/react-query", "axios", "zustand"],
                    "forms-vendor": ["react-hook-form", "@hookform/resolvers", "zod"],
                    "ui-vendor": [
                        "@radix-ui/react-checkbox",
                        "@radix-ui/react-dialog",
                        "@radix-ui/react-dropdown-menu",
                        "@radix-ui/react-label",
                        "@radix-ui/react-progress",
                        "@radix-ui/react-select",
                        "@radix-ui/react-separator",
                        "@radix-ui/react-slot",
                        "@radix-ui/react-switch",
                        "@radix-ui/react-tabs",
                        "@radix-ui/react-tooltip",
                        "lucide-react",
                        "sonner",
                    ],
                    "recharts-vendor": ["recharts"],
                    "motion-vendor": ["framer-motion"],
                },
            },
        },
    },
    server: {
        port: 5173,
        host: true,
    },
});
