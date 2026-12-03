/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,jsx}"],
  theme: {
    extend: {
      colors: {
        ink: "#0f172a",
        muted: "#8b93a7",
        primary: {
          DEFAULT: "#2952e3",
          dark: "#1e3fbf",
        },
        violet: {
          DEFAULT: "#6b3fd4",
          light: "#8b5cf6",
        },
        accent: "#ffc53d",
        correct: "#16a34a",
        wrong: "#e23636",
        canvas: "#eef1f8",
        surface: "#f4f6fb",
        line: "#e7eaf3",
        
        brand: {
          DEFAULT: "#005CB9",
          dark: "#004FA8",
          light: "#1C73C8",
          bg: "#F5F7FB",
          soft: "#EAF4FF",
          placeholder: "#D6E6FF",
          border: "#E5E7EB",
          text: "#1F2937",
          muted: "#6B7280",
        },
        // Estados de validação do formulário de cadastro
        valid: "#7CFC00",
        invalid: "#ffb3b3",
        neutral: "#d0d0d0",
      },
      borderRadius: {
        card: "1.1rem", // era var(--radius-lg)
        "card-sm": "0.8rem", // era var(--radius-md)
      },
    },
  },
  plugins: [],
};
