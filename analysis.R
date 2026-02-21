# Nepal Census Data Analysis
# Load required libraries
library(ggplot2)
library(dplyr)
library(tidyr)
library(gridExtra)
library(here)

# Set working directory to project root (works on any machine)
setwd(here())

# Read data files
whole_data <- read.csv("data/final/whole_dataset(age,gender).csv")
district_data <- read.csv("data/final/district_joined.csv")
belt_data <- read.csv("data/final/belt_data.csv")

# Clean data - remove empty rows
whole_data <- whole_data %>% filter(Age != "" & !is.na(Age))
district_data <- district_data %>% filter(District != "" & !is.na(District))
belt_data <- belt_data %>% filter(Area != "" & !is.na(Area))

# ============================================
# 1. POPULATION PYRAMID from whole_dataset.csv
# ============================================

# Prepare data for pyramid (exclude "All Ages" row)
# Actual data for bars
pyramid_actual <- whole_data %>%
  filter(Age != "All Ages") %>%
  select(Age, Male_Actual, Female_Actual) %>%
  mutate(
    Male = -Male_Actual / 1000000,  # Negative for left side
    Female = Female_Actual / 1000000
  ) %>%
  select(Age, Male, Female) %>%
  pivot_longer(cols = c(Male, Female),
               names_to = "Gender",
               values_to = "Population") %>%
  mutate(Type = "Actual")

# Projection data for lines
pyramid_proj <- whole_data %>%
  filter(Age != "All Ages") %>%
  select(Age, Male_Proj, Female_Proj) %>%
  mutate(
    Male = -Male_Proj / 1000000,  # Negative for left side
    Female = Female_Proj / 1000000
  ) %>%
  select(Age, Male, Female) %>%
  pivot_longer(cols = c(Male, Female),
               names_to = "Gender",
               values_to = "Population") %>%
  mutate(Type = "Projection")

# Combine both datasets
pyramid_data <- bind_rows(pyramid_actual, pyramid_proj)

# Create population pyramid with bars (actual) and lines (projection)
p1 <- ggplot() +
  # Bars for actual data
  geom_bar(data = pyramid_actual, aes(x = Age, y = Population, fill = Gender),
           stat = "identity", alpha = 0.7) +
  # Lines for projection data
  geom_point(data = pyramid_proj, aes(x = Age, y = Population, color = Gender),
             size = 2) +
  geom_line(data = pyramid_proj, aes(x = Age, y = Population, color = Gender, group = Gender),
            linewidth = 1.2) +
  coord_flip() +
  scale_y_continuous(labels = function(x) abs(x),
                     breaks = seq(-1.5, 1.5, 0.5),
                     limits = c(-1.8, 1.8)) +
  scale_fill_manual(values = c("Male" = "#3498db", "Female" = "#e74c3c"),
                    name = "Actual (Bars)") +
  scale_color_manual(values = c("Male" = "#1a5276", "Female" = "#922b21"),
                     name = "Projection (Line)") +
  labs(title = "Nepal Population Pyramid (2021 Census)",
       subtitle = "Actual (Bars) vs Projection (Lines) by Age Group and Gender",
       x = "Age Group",
       y = "Population (Millions)") +
  theme_minimal() +
  theme(
    plot.title = element_text(hjust = 0.5, size = 14, face = "bold"),
    plot.subtitle = element_text(hjust = 0.5, size = 10),
    legend.position = "bottom",
    legend.box = "horizontal"
  )

dir.create("plots", showWarnings = FALSE)
ggsave("plots/population_pyramid.png", p1, width = 10, height = 8, dpi = 150)
print("Saved: plots/population_pyramid.png")

# ============================================
# 2. DISTRICT BAR PLOT - Actual vs Projected
# ============================================

# Select top 20 districts by population for readability
district_plot_data <- district_data %>%
  arrange(desc(Total_Actual)) %>%
  head(20) %>%
  select(District, Total_Actual, Total_Projection) %>%
  pivot_longer(cols = c(Total_Actual, Total_Projection),
               names_to = "Type",
               values_to = "Population")

district_plot_data$Type <- gsub("Total_", "", district_plot_data$Type)

p2 <- ggplot(district_plot_data,
             aes(x = reorder(District, -Population), y = Population / 1000000, fill = Type)) +
  geom_bar(stat = "identity", position = "dodge") +
  scale_fill_manual(values = c("Actual" = "#2ecc71", "Projection" = "#9b59b6")) +
  labs(title = "Nepal District Population: Actual vs Projected",
       subtitle = "Top 20 Districts by Population",
       x = "District",
       y = "Population (Millions)") +
  theme_minimal() +
  theme(
    plot.title = element_text(hjust = 0.5, size = 14, face = "bold"),
    plot.subtitle = element_text(hjust = 0.5, size = 10),
    axis.text.x = element_text(angle = 45, hjust = 1, size = 8),
    legend.position = "bottom"
  )

ggsave("plots/district_comparison.png", p2, width = 12, height = 8, dpi = 150)
print("Saved: plots/district_comparison.png")

# ============================================
# 3. BELT DATA BAR PLOT
# ============================================

belt_plot_data <- belt_data %>%
  select(Area, Total_Actual, Total_Projection) %>%
  pivot_longer(cols = c(Total_Actual, Total_Projection),
               names_to = "Type",
               values_to = "Population")

belt_plot_data$Type <- gsub("Total_", "", belt_plot_data$Type)

p3 <- ggplot(belt_plot_data,
             aes(x = Area, y = Population / 1000000, fill = Type)) +
  geom_bar(stat = "identity", position = "dodge", width = 0.6) +
  scale_fill_manual(values = c("Actual" = "#e67e22", "Projection" = "#1abc9c")) +
  geom_text(aes(label = round(Population / 1000000, 1)),
            position = position_dodge(width = 0.6),
            vjust = -0.5, size = 4) +
  labs(title = "Nepal Population by Geographic Belt",
       subtitle = "Actual vs Projected Population",
       x = "Geographic Belt",
       y = "Population (Millions)") +
  theme_minimal() +
  theme(
    plot.title = element_text(hjust = 0.5, size = 14, face = "bold"),
    plot.subtitle = element_text(hjust = 0.5, size = 10),
    legend.position = "bottom"
  ) +
  ylim(0, 18)

ggsave("plots/belt_comparison.png", p3, width = 8, height = 6, dpi = 150)
print("Saved: plots/belt_comparison.png")

# ============================================
# 4. PIE CHART - Top 5 Districts by Absolute Error
# ============================================

# Calculate percentage error
district_data <- district_data %>%
  mutate(
    Discrepancy = abs(Total_Actual - Total_Projection),
    Pct_Error = (Discrepancy / Total_Actual) * 100
  )

# Top 5 by absolute error
top5_abs <- district_data %>%
  arrange(desc(Discrepancy)) %>%
  head(5) %>%
  pull(District)

print("Top 5 districts by absolute error:")
print(top5_abs)

# Custom colors for pie charts
pie_colors <- c("#3498db", "#e74c3c", "#2ecc71", "#f39c12", "#9b59b6", "#95a5a6")

# Census data for absolute error top 5
pct_census_data <- district_data %>%
  mutate(Category = ifelse(District %in% top5_abs, District, "Other")) %>%
  group_by(Category) %>%
  summarise(Population = sum(Total_Actual)) %>%
  mutate(Percentage = Population / sum(Population) * 100,
         Label = paste0(Category, " (", round(Percentage, 2), "%)"))

# Reorder so "Other" is last
other_label_census <- pct_census_data$Label[grepl("^Other", pct_census_data$Label)]
pct_census_data$Label <- factor(pct_census_data$Label,
  levels = c(setdiff(pct_census_data$Label, other_label_census), other_label_census))

# Projection data for absolute error top 5
pct_proj_data <- district_data %>%
  mutate(Category = ifelse(District %in% top5_abs, District, "Other")) %>%
  group_by(Category) %>%
  summarise(Population = sum(Total_Projection)) %>%
  mutate(Percentage = Population / sum(Population) * 100,
         Label = paste0(Category, " (", round(Percentage, 2), "%)"))

# Reorder so "Other" is last
other_label_proj <- pct_proj_data$Label[grepl("^Other", pct_proj_data$Label)]
pct_proj_data$Label <- factor(pct_proj_data$Label,
  levels = c(setdiff(pct_proj_data$Label, other_label_proj), other_label_proj))

# Create Census pie (left) - percentages in legend
p_pct_census <- ggplot(pct_census_data, aes(x = "", y = Population, fill = Label)) +
  geom_bar(stat = "identity", width = 1) +
  coord_polar("y", start = 0) +
  scale_fill_manual(values = pie_colors) +
  labs(title = "Census", fill = "") +
  theme_void() +
  theme(
    plot.title = element_text(hjust = 0.5, size = 14, face = "bold"),
    legend.position = "bottom",
    legend.text = element_text(size = 9)
  ) +
  guides(fill = guide_legend(ncol = 2))

# Create Projection pie (right) - percentages in legend
p_pct_proj <- ggplot(pct_proj_data, aes(x = "", y = Population, fill = Label)) +
  geom_bar(stat = "identity", width = 1) +
  coord_polar("y", start = 0) +
  scale_fill_manual(values = pie_colors) +
  labs(title = "Projection", fill = "") +
  theme_void() +
  theme(
    plot.title = element_text(hjust = 0.5, size = 14, face = "bold"),
    legend.position = "bottom",
    legend.text = element_text(size = 9)
  ) +
  guides(fill = guide_legend(ncol = 2))

# Combine side-by-side
p4 <- grid.arrange(p_pct_census, p_pct_proj, ncol = 2,
                   top = "Top 5 Districts by Absolute Error (Actual - Projection) as shares of total population")

ggsave("plots/pie_chart_percent_error.png", p4, width = 12, height = 6, dpi = 150)
print("Saved: plots/pie_chart_percent_error.png")

# ============================================
# 5. DISTRIBUTION OF RELATIVE PROJECTION ERROR - DISTRICTS
# ============================================

# Calculate relative projection error for each district
district_error <- district_data %>%
  mutate(
    Relative_Error = (Total_Projection - Total_Actual) / Total_Actual * 100
  )

p5 <- ggplot(district_error, aes(x = Relative_Error)) +
  geom_histogram(aes(y = after_stat(density)), bins = 20, fill = "#3498db", alpha = 0.7, color = "white") +
  geom_density(color = "#e74c3c", linewidth = 1.2) +
  geom_vline(xintercept = 0, linetype = "dashed", color = "black", linewidth = 0.8) +
  labs(title = "Distribution of Relative Projection Error Across Districts",
       subtitle = "Error = (Projected - Actual) / Actual × 100",
       x = "Relative Projection Error (%)",
       y = "Density") +
  theme_minimal() +
  theme(
    plot.title = element_text(hjust = 0.5, size = 14, face = "bold"),
    plot.subtitle = element_text(hjust = 0.5, size = 10)
  )

ggsave("plots/district_error_distribution.png", p5, width = 10, height = 6, dpi = 150)
print("Saved: plots/district_error_distribution.png")

# ============================================
# 6. DISTRIBUTION OF RELATIVE PROJECTION ERROR - AGE GROUPS
# ============================================

# Calculate relative projection error for each age group (excluding "All Ages")
age_error <- whole_data %>%
  filter(Age != "All Ages") %>%
  mutate(
    Relative_Error = (Total_Proj - Total_Actual) / Total_Actual * 100
  )

p6 <- ggplot(age_error, aes(x = Relative_Error)) +
  geom_histogram(aes(y = after_stat(density)), bins = 12, fill = "#9b59b6", alpha = 0.7, color = "white") +
  geom_density(color = "#e67e22", linewidth = 1.2) +
  geom_vline(xintercept = 0, linetype = "dashed", color = "black", linewidth = 0.8) +
  labs(title = "Distribution of Relative Projection Error Across Age Groups",
       subtitle = "Error = (Projected - Actual) / Actual × 100",
       x = "Relative Projection Error (%)",
       y = "Density") +
  theme_minimal() +
  theme(
    plot.title = element_text(hjust = 0.5, size = 14, face = "bold"),
    plot.subtitle = element_text(hjust = 0.5, size = 10)
  )

ggsave("plots/age_error_distribution.png", p6, width = 10, height = 6, dpi = 150)
print("Saved: plots/age_error_distribution.png")

# ============================================
# Display all plots
# ============================================

print(p1)
print(p2)
print(p3)
print(p4)
print(p5)
print(p6)

cat("\n=== All plots generated successfully! ===\n")
cat("Files saved in plots/:\n")
cat("  - plots/population_pyramid.png\n")
cat("  - plots/district_comparison.png\n")
cat("  - plots/belt_comparison.png\n")
cat("  - plots/pie_chart_percent_error.png\n")
cat("  - plots/district_error_distribution.png\n")
cat("  - plots/age_error_distribution.png\n")
