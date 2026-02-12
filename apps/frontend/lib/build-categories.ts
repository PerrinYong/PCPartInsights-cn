export type BuildCategory = {
  slug: string
  label: string
  apiCategory: string
}

export const BUILD_CATEGORIES: BuildCategory[] = [
  { slug: "cpu", label: "CPU", apiCategory: "CPU" },
  { slug: "cpu-cooler", label: "CPU Cooler", apiCategory: "CPUCooler" },
  { slug: "motherboard", label: "Motherboard", apiCategory: "Motherboard" },
  { slug: "memory", label: "Memory", apiCategory: "RAM" },
  { slug: "storage", label: "Storage", apiCategory: "Storage" },
  { slug: "video-card", label: "Video Card", apiCategory: "GPU" },
  { slug: "case", label: "Case", apiCategory: "PCCase" },
  { slug: "power-supply", label: "Power Supply", apiCategory: "PSU" },
  { slug: "operating-system", label: "Operating System", apiCategory: "OS" }
]

export function findCategoryBySlug(slug: string) {
  return BUILD_CATEGORIES.find((x) => x.slug === slug)
}
