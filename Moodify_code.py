import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import pandas as pd
import os

# ---- Merge Sort Implementation ----
def merge_sort(df, column):
    def merge_sort_indices(values):
        if len(values) <= 1:
            return values
        mid = len(values) // 2
        left = merge_sort_indices(values[:mid])
        right = merge_sort_indices(values[mid:])
        return merge_indices(left, right)

    def merge_indices(left, right):
        merged = []
        i = j = 0
        while i < len(left) and j < len(right):
            if df[column].iloc[left[i]] <= df[column].iloc[right[j]]:
                merged.append(left[i])
                i += 1
            else:
                merged.append(right[j])
                j += 1
        merged.extend(left[i:])
        merged.extend(right[j:])
        return merged

    indices = merge_sort_indices(list(range(len(df))))
    return df.iloc[indices].reset_index(drop=True)


# ---- Similarity and Graph Building ----
def calculate_similarity(song1, song2, tempo_range, energy_range, threshold=0.1):
    energy_diff = abs(song1['energy'] - song2['energy'])
    tempo_diff = abs(song1['tempo'] - song2['tempo']) / (tempo_range[1] - tempo_range[0])
    mood_match = 1 if song1['mood'] == song2['mood'] else 0
    weighted_diff = (energy_diff * 0.4) + (tempo_diff * 0.3) + ((1 - mood_match) * 0.3)
    return weighted_diff < threshold


def build_graph(songs_list, tempo_range, energy_range, threshold=0.1):
    graph = {i: [] for i in range(len(songs_list))}
    for i in range(len(songs_list)):
        for j in range(i + 1, len(songs_list)):
            if calculate_similarity(songs_list[i], songs_list[j], tempo_range, energy_range, threshold):
                graph[i].append(j)
                graph[j].append(i)
    return graph


def dfs_cluster(graph, start_node, visited, current_cluster):
    stack = [start_node]
    while stack:
        node = stack.pop()
        if not visited[node]:
            visited[node] = True
            current_cluster.append(node)
            for neighbor in graph[node]:
                if not visited[neighbor]:
                    stack.append(neighbor)


def greedy_assign_leftovers(songs_list, initial_clusters, tempo_range, energy_range):
    all_indices = set(range(len(songs_list)))
    clustered_indices = set(idx for cluster in initial_clusters for idx in cluster)
    leftover_indices = sorted(list(all_indices - clustered_indices))
    for song_index in leftover_indices:
        best_cluster, best_score = -1, float('inf')
        for i, cluster in enumerate(initial_clusters):
            total = 0
            for member in cluster:
                diff = abs(songs_list[song_index]['energy'] - songs_list[member]['energy'])
                total += diff
            avg_diff = total / len(cluster)
            if avg_diff < best_score:
                best_score, best_cluster = avg_diff, i
        if best_cluster != -1:
            initial_clusters[best_cluster].append(song_index)
    return initial_clusters


# ---- Main Playlist Generator ----
def run_playlist_generator(file_path, output_listbox):
    try:
        df = pd.read_csv(file_path)
        df.columns = [c.lower().strip() for c in df.columns]
        required_cols = ['title', 'artist', 'energy', 'tempo', 'mood']
        for col in required_cols:
            if col not in df.columns:
                messagebox.showerror("Error", f"Missing required column: '{col}'")
                return

        df = merge_sort(df, 'energy')
        songs_list = df.to_dict('records')
        tempo_range = (df['tempo'].min(), df['tempo'].max())
        energy_range = (df['energy'].min(), df['energy'].max())

        moods = df['mood'].unique()
        os.makedirs("Generated_Playlists", exist_ok=True)
        output_listbox.delete(0, tk.END)

        for mood in moods:
            df_mood = df[df['mood'].str.lower() == mood.lower()]
            if df_mood.empty:
                continue

            songs_mood = df_mood.to_dict('records')
            graph = build_graph(songs_mood, tempo_range, energy_range, threshold=0.06)
            visited = [False] * len(songs_mood)
            clusters = []

            for i in range(len(songs_mood)):
                if not visited[i]:
                    cluster = []
                    dfs_cluster(graph, i, visited, cluster)
                    if len(cluster) >= 3:
                        clusters.append(cluster)

            clusters = greedy_assign_leftovers(songs_mood, clusters, tempo_range, energy_range)
            all_indices = sorted(set(idx for cluster in clusters for idx in cluster))
            pl_df = pd.DataFrame([songs_mood[idx] for idx in all_indices])
            out = f"Generated_Playlists/{mood}_playlist.csv"
            pl_df.to_csv(out, index=False)
            output_listbox.insert(tk.END, out)

        messagebox.showinfo("Success", "Playlists generated successfully!")
    except Exception as e:
        messagebox.showerror("Error", str(e))


# ---- Playlist Viewer ----
def open_playlist(event):
    selected = event.widget.curselection()
    if not selected:
        return
    file_path = event.widget.get(selected[0])
    try:
        df = pd.read_csv(file_path)

        # Create a new window
        viewer = tk.Toplevel(root)
        viewer.title(os.path.basename(file_path))
        viewer.geometry("700x400")
        viewer.configure(bg="#222831")

        tk.Label(viewer, text=f"{os.path.basename(file_path)}",
                 bg="#222831", fg="#00ADB5", font=("Helvetica", 14, "bold")).pack(pady=10)

        frame = tk.Frame(viewer, bg="#222831")
        frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # Scrollbars
        y_scroll = tk.Scrollbar(frame, orient="vertical")
        y_scroll.pack(side=tk.RIGHT, fill=tk.Y)

        tree = ttk.Treeview(frame, columns=list(df.columns), show="headings", yscrollcommand=y_scroll.set)
        y_scroll.config(command=tree.yview)
        tree.pack(fill=tk.BOTH, expand=True)

        for col in df.columns:
            tree.heading(col, text=col.title())
            tree.column(col, width=150)

        for _, row in df.iterrows():
            tree.insert("", tk.END, values=list(row))

        viewer.mainloop()
    except Exception as e:
        messagebox.showerror("Error", f"Could not open file:\n{e}")


# ---- GUI ----
def browse_file(entry):
    file_path = filedialog.askopenfilename(filetypes=[("CSV Files", "*.csv")])
    if file_path:
        entry.delete(0, tk.END)
        entry.insert(0, file_path)


root = tk.Tk()
root.title("🎵 Music Playlist Generator")
root.geometry("900x600")
root.configure(bg="#2B303A")

main_color = "#00ADB5"
text_color = "#EEEEEE"

# Title
tk.Label(root, text="🎵Moodify", font=("Helvetica", 22, "bold"), bg="#2B303A", fg=main_color).pack(pady=20)
tk.Label(root, text="Select your music CSV file:", bg="#2B303A", fg=text_color, font=("Arial", 12)).pack()

entry_path = tk.Entry(root, width=60, font=("Arial", 12))
entry_path.pack(pady=10)

tk.Button(root, text="Browse", command=lambda: browse_file(entry_path),
          bg=main_color, fg="white", activebackground="#007B7F", font=("Arial", 10, "bold")).pack()

tk.Button(root, text="Generate Playlists", command=lambda: run_playlist_generator(entry_path.get(), output_listbox),
          bg=main_color, fg="white", activebackground="#007B7F", font=("Arial", 11, "bold")).pack(pady=15)

tk.Label(root, text="Generated Playlists:", bg="#2B303A", fg=text_color, font=("Arial", 12)).pack(pady=(10, 5))

output_listbox = tk.Listbox(root, width=70, height=10, font=("Consolas", 11),
                            bg="#393E46", fg="white", selectbackground=main_color, relief="flat")
output_listbox.pack(pady=10)
output_listbox.bind("<Double-1>", open_playlist)

tk.Label(root, text="Double-click a playlist to open it", bg="#2B303A", fg="#AAAAAA", font=("Arial", 10, "italic")).pack()

root.mainloop()
