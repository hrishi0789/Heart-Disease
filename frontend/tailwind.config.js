var config = {
    darkMode: ["class", '[data-theme="dark"]'],
    content: ["./index.html", "./src/**/*.{ts,tsx}"],
    theme: {
        extend: {
            fontFamily: {
                sans: ["Inter", "ui-sans-serif", "system-ui"],
                heading: ["Cal Sans", "Inter", "ui-sans-serif", "system-ui"],
                mono: ["JetBrains Mono", "ui-monospace", "SFMono-Regular", "Menlo", "monospace"],
            },
            colors: {
                bg: {
                    primary: "var(--bg-primary)",
                    secondary: "var(--bg-secondary)",
                    card: "var(--bg-card)",
                    elevated: "var(--bg-elevated)",
                },
                border: {
                    DEFAULT: "var(--border)",
                    subtle: "var(--border-subtle)",
                },
                text: {
                    primary: "var(--text-primary)",
                    secondary: "var(--text-secondary)",
                    muted: "var(--text-muted)",
                },
                accent: {
                    primary: "var(--accent-primary)",
                    "primary-hover": "var(--accent-primary-hover)",
                    secondary: "var(--accent-secondary)",
                    success: "var(--accent-success)",
                    warning: "var(--accent-warning)",
                    danger: "var(--accent-danger)",
                    teal: "var(--accent-teal)",
                    rose: "var(--accent-rose)",
                },
            },
            boxShadow: {
                sm: "var(--shadow-sm)",
                md: "var(--shadow-md)",
                lg: "var(--shadow-lg)",
                "glow-blue": "var(--shadow-glow-blue)",
                "glow-purple": "var(--shadow-glow-purple)",
            },
            keyframes: {
                shimmer: {
                    "0%": { backgroundPosition: "200% 0" },
                    "100%": { backgroundPosition: "-200% 0" },
                },
                mesh: {
                    "0%": { backgroundPosition: "0% 50%" },
                    "50%": { backgroundPosition: "100% 50%" },
                    "100%": { backgroundPosition: "0% 50%" },
                },
                pulseBorder: {
                    "0%, 100%": { boxShadow: "0 0 0 0 rgba(220, 38, 38, 0.3)" },
                    "50%": { boxShadow: "0 0 0 10px rgba(220, 38, 38, 0)" },
                },
            },
            animation: {
                shimmer: "shimmer 1.6s linear infinite",
                mesh: "mesh 15s ease infinite",
                "pulse-border": "pulseBorder 2.2s ease-in-out infinite",
            },
        },
    },
    plugins: [],
};
export default config;
