import { Badge } from '@/components/ui/badge';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';

function getToneClass(index) {
  if (index >= 80) {
    return 'bg-emerald-100';
  }
  if (index >= 65) {
    return 'bg-amber-100';
  }
  return 'bg-rose-100';
}

export function ConceptHeatmap({ items }) {
  return (
    <Card className="rounded-none border-2 border-black shadow-[6px_6px_0px_0px_#000]">
      <CardHeader>
        <CardTitle>Concept Heatmap</CardTitle>
        <CardDescription>Concept-level view of strength, risk, and lag concentration</CardDescription>
      </CardHeader>
      <CardContent>
        {items?.length ? (
          <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-3">
            {items.map((item) => (
              <div key={item.conceptId} className={`rounded-none border-2 border-black p-4 ${getToneClass(item.cognitive_index)}`}>
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div>
                    <p className="font-semibold">{item.conceptTitle}</p>
                    <p className="text-sm text-muted-foreground">{item.chapterTitle}</p>
                  </div>
                  <p className="text-2xl font-bold">{item.cognitive_index}</p>
                </div>
                <div className="mt-4 flex flex-wrap gap-2">
                  <Badge variant="outline">{item.retention_risk} retention risk</Badge>
                  <Badge variant={item.lag_severity === 'high' ? 'destructive' : 'secondary'}>
                    {item.lag_type === 'none' ? 'stable' : item.lag_type.replace(/_/g, ' ')}
                  </Badge>
                </div>
              </div>
            ))}
          </div>
        ) : (
          <div className="rounded-none border-2 border-dashed border-black/40 p-6 text-sm text-muted-foreground">
            Concept-level scoring will appear here after you complete a few lessons.
          </div>
        )}
      </CardContent>
    </Card>
  );
}
