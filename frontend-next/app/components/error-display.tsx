import { Card, CardContent } from '../../components/ui/card';

interface ErrorDisplayProps {
    error: string | null;
}

export function ErrorDisplay({ error }: ErrorDisplayProps) {
    if (!error) return null;

    return (
        <Card className="border-red-200 bg-red-50">
            <CardContent className="pt-6">
                <p className="text-red-600">{error}</p>
            </CardContent>
        </Card>
    );
} 