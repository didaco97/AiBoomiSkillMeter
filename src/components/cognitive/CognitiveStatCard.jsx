import { Card, CardContent } from '@/components/ui/card';

export function CognitiveStatCard({ icon: Icon, label, value, detail, accentClass = 'text-primary' }) {
  return (
    <Card className="rounded-none border-2 border-black shadow-[6px_6px_0px_0px_#000]">
      <CardContent className="flex items-center gap-3 p-4">
        <div className={`flex h-11 w-11 items-center justify-center border border-black bg-white ${accentClass}`}>
          <Icon className="h-5 w-5" />
        </div>
        <div>
          <p className="text-2xl font-bold">{value}</p>
          <p className="text-xs font-medium uppercase tracking-[0.2em] text-muted-foreground">{label}</p>
          {detail ? <p className="mt-1 text-xs text-muted-foreground">{detail}</p> : null}
        </div>
      </CardContent>
    </Card>
  );
}
