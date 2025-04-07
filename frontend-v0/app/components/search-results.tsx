import { CheckCircle, ArrowRight } from "lucide-react"
import { Card, CardContent } from "@/components/ui/card"

export function SearchResults() {
  return (
    <div className="space-y-8">
      <Card className="border-2 border-gray-200 rounded-lg shadow-sm">
        <CardContent className="p-6">
          <div className="flex items-start gap-2 mb-4">
            <CheckCircle className="h-6 w-6 text-green-600 mt-1 flex-shrink-0" />
            <h2 className="text-2xl font-bold">Recommended NAICS Code</h2>
          </div>

          <div className="mb-6">
            <h3 className="text-3xl font-bold mb-2">11142</h3>
            <p className="text-2xl">Nursery and Floriculture Production</p>
            <p className="mt-2 text-lg">
              <span className="font-semibold">Confidence:</span>{" "}
              <span className="text-green-600 font-semibold">High</span>
            </p>
          </div>

          <div className="text-gray-800 mb-6">
            <p className="mb-4">
              This industry comprises establishments primarily engaged in (1) growing nursery and floriculture products
              (e.g., nursery stock, shrubbery, cut flowers, flower seeds, foliage plants) under cover or in open fields
              and/or (2) growing short rotation woody trees with a growing and harvesting cycle of 10 years or less for
              pulp or tree stock (e.g., cut Christmas trees, cottonwoods).
            </p>
          </div>

          <div className="border-t border-gray-200 pt-4">
            <div className="flex items-center gap-2 mb-2">
              <ArrowRight className="h-5 w-5 text-gray-700" />
              <h4 className="text-xl font-semibold">Why this was selected:</h4>
            </div>
            <p className="text-gray-800">
              The business involves growing and selling potted plants and trees, which matches this classification
              directly.
            </p>
          </div>
        </CardContent>
      </Card>

      <div>
        <h3 className="text-xl font-bold mb-4">Other Possible Matches:</h3>

        <Card className="border border-gray-200 rounded-lg mb-4">
          <CardContent className="p-4">
            <div className="flex justify-between items-start">
              <div>
                <h4 className="text-lg font-bold">11121</h4>
                <p className="text-lg">Vegetable and Melon Farming</p>
                <p className="text-gray-700 mt-1">Growing vegetable and melon bedding plants...</p>
              </div>
              <div className="text-right">
                <p className="font-semibold">
                  Confidence: <span className="text-yellow-600">Medium</span>
                </p>
              </div>
            </div>
          </CardContent>
        </Card>

        <Card className="border border-gray-200 rounded-lg">
          <CardContent className="p-4">
            <div className="flex justify-between items-start">
              <div>
                <h4 className="text-lg font-bold">44424</h4>
                <p className="text-lg">Nursery, Garden Center, and Farm Supply Retailers</p>
                <p className="text-gray-700 mt-1">Retail sales of nursery and garden products...</p>
              </div>
              <div className="text-right">
                <p className="font-semibold">
                  Confidence: <span className="text-yellow-600">Medium</span>
                </p>
              </div>
            </div>
          </CardContent>
        </Card>
      </div>
    </div>
  )
}

