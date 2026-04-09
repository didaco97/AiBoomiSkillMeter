import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Loader2 } from 'lucide-react';

function formatDueDate(value) {
  return new Date(value).toLocaleDateString('en', { month: 'short', day: 'numeric' });
}

const scoreOptions = [
  { label: 'Need Review', score: 45, variant: 'outline' },
  { label: 'Getting There', score: 70, variant: 'secondary' },
  { label: 'Locked In', score: 90, variant: 'default' },
];

export function RecallSchedule({ sessions, completingRecallId, onComplete }) {
  return (
    <Card className="rounded-none border-2 border-black shadow-[6px_6px_0px_0px_#000]">
      <CardHeader>
        <CardTitle>Recall Queue</CardTitle>
        <CardDescription>Log a quick recall score to advance the next review</CardDescription>
      </CardHeader>
      <CardContent className="space-y-3">
        {sessions?.length ? sessions.map((session) => {
          const isSubmitting = completingRecallId === session.id;
          return (
            <div key={session.id} className="rounded-none border-2 border-black bg-white p-4">
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div>
                  <p className="font-semibold">{session.conceptTitle}</p>
                  <p className="text-sm text-muted-foreground">{session.chapterTitle}</p>
                </div>
                <Badge variant="outline">Due {formatDueDate(session.scheduled_date)}</Badge>
              </div>

              <div className="mt-3 flex flex-wrap items-center gap-2">
                <span className="text-xs uppercase tracking-[0.2em] text-muted-foreground">
                  Review {session.repetition_number}
                </span>
                <span className="text-xs uppercase tracking-[0.2em] text-muted-foreground">
                  {session.interval_days} day interval
                </span>
              </div>

              <div className="mt-4 flex flex-wrap gap-2">
                {scoreOptions.map((option) => (
                  <Button
                    key={`${session.id}-${option.score}`}
                    variant={option.variant}
                    disabled={isSubmitting}
                    onClick={() => onComplete(session.id, option.score)}
                    className="rounded-none border-2 border-black"
                  >
                    {isSubmitting ? (
                      <>
                        <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                        Saving
                      </>
                    ) : option.label}
                  </Button>
                ))}
              </div>
            </div>
          );
        }) : (
          <div className="rounded-none border-2 border-dashed border-black/40 p-6 text-sm text-muted-foreground">
            No recall sessions are queued right now.
          </div>
        )}
      </CardContent>
    </Card>
  );
}
