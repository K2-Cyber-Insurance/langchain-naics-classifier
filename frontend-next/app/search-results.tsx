import { CheckCircle, ArrowRight } from "lucide-react"; // Use lucide-react icons

// Interface for the main classification result (from LLM re-ranker)
interface BestMatchResult {
    naics_code: string;
    title: string;
    description: string;
    explanation: string;
    confidence?: string;
}

// Interface for other matches (from Pinecone, before re-ranking)
interface OtherMatchResult {
    naics_code: string;
    title: string;
    description: string;
    score?: number; // Pinecone similarity score
    // Add other relevant fields from Pinecone metadata if needed
}

// Combined structure expected from the API
interface ApiResult {
    best_match: BestMatchResult;
    other_matches: OtherMatchResult[];
}

interface SearchResultsProps {
    // result prop now expects the combined structure
    result: ApiResult | null; 
}

export function SearchResults({ result }: SearchResultsProps) {
    if (!result || !result.best_match) return null; // Check if result and best_match exist

    const bestMatch = result.best_match;
    const otherMatches = result.other_matches || []; // Ensure other_matches is an array

    const confidence = bestMatch.confidence || 'High'; 
    const confidenceColor = confidence.toLowerCase() === 'high' ? 'text-green-600' : 
                            confidence.toLowerCase() === 'medium' ? 'text-yellow-600' : 'text-red-600';

    return (
        <div className="space-y-8">
            {/* --- Best Match Card (Using plain div) --- */}
            <div className="border-2 border-gray-200 rounded-lg shadow-sm p-6"> 
                <div className="flex items-start gap-2 mb-4">
                    <CheckCircle className="h-6 w-6 text-green-600 mt-1 flex-shrink-0" />
                    <h2 className="text-2xl font-bold">Recommended NAICS Code</h2>
                </div>

                <div className="mb-6"> 
                    <h3 className="text-3xl font-bold mb-2">{bestMatch.naics_code}</h3>
                    <p className="text-2xl">{bestMatch.title}</p> 
                    <p className="mt-2 text-lg">
                        <span className="font-semibold">Confidence:</span>{" "}
                        <span className={`${confidenceColor} font-semibold`}>{confidence}</span>
                    </p>
                </div>

                <div className="text-gray-800 mb-6">
                    <p className="mb-4">{bestMatch.description}</p>
                </div>

                <div className="border-t border-gray-200 pt-4">
                    <div className="flex items-center gap-2 mb-2">
                        <ArrowRight className="h-5 w-5 text-gray-700" />
                        <h4 className="text-xl font-semibold">Why this was selected:</h4>
                    </div>
                    <p className="text-gray-800">{bestMatch.explanation}</p>
                </div>
            </div> 

            {/* --- Other Possible Matches Section (Using plain divs) --- */}
            {otherMatches.length > 0 && (
                <div>
                    <h3 className="text-xl font-bold mb-4">Other Possible Matches:</h3>
                    <div className="space-y-4">
                        {otherMatches.map((match, index) => (
                            <div key={index} className="border border-gray-200 rounded-lg shadow-none mb-4 p-4"> 
                                <div className="flex justify-between items-start gap-4">
                                    <div className="min-w-0">
                                        <h4 className="text-lg font-bold">{match.naics_code}</h4>
                                        <p className="text-lg">{match.title}</p>
                                        <p className="text-gray-700 mt-1 text-sm">
                                            {match.description}
                                        </p>
                                    </div>
                                    {match.score !== undefined && (
                                        <div className="text-right text-sm flex-shrink-0 whitespace-nowrap">
                                            <p className="font-semibold text-gray-700"> 
                                                Match confidence: {(match.score * 100).toFixed(0)}%
                                            </p> 
                                        </div>
                                    )}
                                </div>
                            </div> 
                        ))}
                    </div>
                </div>
            )}
        </div>
    );
}

