import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';

function formatShortDate(value) {
  return new Date(value).toLocaleDateString('en', { month: 'short', day: 'numeric' });
}

export function VelocityGraph({ data }) {
  return (
    <Card className="rounded-none border-2 border-black shadow-[6px_6px_0px_0px_#000]">
      <CardHeader>
        <CardTitle>Learning Velocity</CardTitle>
        <CardDescription>How quickly comprehension is improving over time</CardDescription>
      </CardHeader>
      <CardContent>
        <div className="h-64">
          {data?.length ? (
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={data}>
                <CartesianGrid strokeDasharray="4 4" stroke="rgba(0,0,0,0.2)" />
                <XAxis dataKey="date" tickFormatter={formatShortDate} />
                <YAxis domain={[0, 100]} />
                <Tooltip
                  labelFormatter={formatShortDate}
                  contentStyle={{ borderRadius: '0px', border: '2px solid black', boxShadow: '4px 4px 0px 0px #000' }}
                />
                <Line
                  type="monotone"
                  dataKey="comprehension_speed"
                  stroke="black"
                  strokeWidth={2}
                  dot={{ fill: 'white', stroke: 'black', strokeWidth: 2, r: 4 }}
                />
              </LineChart>
            </ResponsiveContainer>
          ) : (
            <div className="flex h-full items-center justify-center text-sm text-muted-foreground">
              No trend yet. Your next completed concept will start this chart.
            </div>
          )}
        </div>
      </CardContent>
    </Card>
  );
}
