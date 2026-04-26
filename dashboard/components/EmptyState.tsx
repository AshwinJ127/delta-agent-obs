export function EmptyState({ message }: { message: string }) {
  return (
    <div className="flex items-center justify-center h-40 text-zinc-500 text-sm">{message}</div>
  );
}
