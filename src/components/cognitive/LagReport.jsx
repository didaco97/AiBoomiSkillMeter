import { Badge } from '@/components/ui/badge';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';

function getSeverityVariant(severity) {
  if (severity === 'high') {
    return 'destructive';
  }
  if (severity === 'medium') {
    return 'secondary';
  }
  return 'outline';
}

function formatLagType(value) {
  return value.replace(/_/g, ' ');
}

export function LagReport({ items }) {
  return (
    <Card className="rounded-none border-2 border-black shadow-[6px_6px_0px_0px_#000]">
      <CardHeader>
        <CardTitle>Lag Zones</CardTitle>
        <CardDescription>Concepts that need the most support right now</CardDescription>
      </CardHeader>
      <CardContent className="space-y-3">
        {items?.length ? items.map((item) => (
          <div key={item.id} className="rounded-none border-2 border-black bg-white p-4">
            <div className="flex flex-wrap items-start justify-between gap-3">
              <div>
                <p className="font-semibold">{item.conceptTitle}</p>
                <p className="text-sm text-muted-foreground">{item.chapterTitle}</p>
              </div>
              <Badge variant={getSeverityVariant(item.lag_severity)}>
                {formatLagType(item.lag_type)} · {item.lag_severity}
              </Badge>
            </div>
            <p className="mt-3 text-sm text-muted-foreground">{item.recommended_action}</p>
          </div>
        )) : (
          <div className="rounded-none border-2 border-dashed border-black/40 p-6 text-sm text-muted-foreground">
            No active lag zones right now. Keep your current rhythm and stay consistent with recall.
          </div>
        )}
      </CardContent>
    </Card>
  );
}
