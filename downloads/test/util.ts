/**
 * 最大圆覆盖问题 - TypeScript实现
 * 问题：给定N个目标点，找到能覆盖最多目标的手榴弹投掷位置
 */

// 类型定义
interface Point {
    x: number;
    y: number;
    id?: number;
}

interface Target extends Point {
    id: number;
}

interface Bounds {
    x1: number;
    y1: number;
    x2: number;
    y2: number;
}

interface CoverageResult {
    center: Point | null;
    coveredCount: number;
    coveredTargets: Target[];
    coverageRatio: number;
    radius: number;
}

interface SearchArea {
    area: Bounds;
    method: string;
    priority: number;
}

interface OptimizationResult {
    optimizationSteps: Record<string, any>;
    searchAreas: SearchArea[];
    finalResult: CoverageResult;
    performance: {
        originalArea: number;
        optimizedArea: number;
        reductionRatio: number;
        targetCount: number;
    };
}

/**
 * 最大圆覆盖问题 - 优化版本
 * 在初期就缩小搜索范围，避免指数级复杂度
 */
export class OptimizedCircleCoverage {
    private targets: Target[] = [];
    private radius: number = 0;
    private bounds: Bounds = { x1: 0, y1: 0, x2: 0, y2: 0 };

    /**
     * 设置问题数据
     */
    setData(targets: Target[], radius: number, bounds?: Bounds): void {
        this.targets = targets;
        this.radius = radius;
        this.bounds = bounds || this.calculateBounds();
    }

    /**
     * 计算边界
     */
    private calculateBounds(): Bounds {
        if (this.targets.length === 0) {
            return { x1: 0, y1: 0, x2: 0, y2: 0 };
        }
        
        let x1 = this.targets[0].x, y1 = this.targets[0].y;
        let x2 = this.targets[0].x, y2 = this.targets[0].y;
        
        for (const target of this.targets) {
            x1 = Math.min(x1, target.x);
            y1 = Math.min(y1, target.y);
            x2 = Math.max(x2, target.x);
            y2 = Math.max(y2, target.y);
        }
        
        return { 
            x1: x1 - this.radius, 
            y1: y1 - this.radius, 
            x2: x2 + this.radius, 
            y2: y2 + this.radius 
        };
    }

    /**
     * 计算两点间距离
     */
    private distance(p1: Point, p2: Point): number {
        return Math.sqrt((p1.x - p2.x) ** 2 + (p1.y - p2.y) ** 2);
    }

    /**
     * 策略1：空间分区 + 密度热点识别
     */
    spatialPartitionMethod(gridSize: number = 20): {
        method: string;
        densityGrid: Array<Array<{ density: number; targets: Target[]; centerX: number; centerY: number }>>;
        highDensityCells: Array<{ density: number; targets: Target[]; centerX: number; centerY: number; gridX: number; gridY: number }>;
        maxDensity: number;
        threshold: number;
        searchArea: Bounds | null;
    } {
        const stepX = (this.bounds.x2 - this.bounds.x1) / gridSize;
        const stepY = (this.bounds.y2 - this.bounds.y1) / gridSize;
        
        // 统计每个网格的目标密度
        const densityGrid: Array<Array<{ density: number; targets: Target[]; centerX: number; centerY: number }>> = [];
        let maxDensity = 0;
        
        for (let i = 0; i < gridSize; i++) {
            const row: Array<{ density: number; targets: Target[]; centerX: number; centerY: number }> = [];
            for (let j = 0; j < gridSize; j++) {
                const centerX = this.bounds.x1 + (i + 0.5) * stepX;
                const centerY = this.bounds.y1 + (j + 0.5) * stepY;
                
                let density = 0;
                const targetsInCell: Target[] = [];
                
                for (const target of this.targets) {
                    if (this.distance({ x: centerX, y: centerY }, target) <= this.radius) {
                        density++;
                        targetsInCell.push(target);
                    }
                }
                
                row.push({ density, targets: targetsInCell, centerX, centerY });
                maxDensity = Math.max(maxDensity, density);
            }
            densityGrid.push(row);
        }
        
        // 识别高密度区域（密度 >= 最大密度的50%）
        const threshold = Math.max(1, Math.floor(maxDensity * 0.5));
        const highDensityCells: Array<{ density: number; targets: Target[]; centerX: number; centerY: number; gridX: number; gridY: number }> = [];
        
        for (let i = 0; i < gridSize; i++) {
            for (let j = 0; j < gridSize; j++) {
                if (densityGrid[i][j].density >= threshold) {
                    highDensityCells.push({
                        ...densityGrid[i][j],
                        gridX: i,
                        gridY: j
                    });
                }
            }
        }
        
        return {
            method: 'spatial_partition',
            densityGrid,
            highDensityCells,
            maxDensity,
            threshold,
            searchArea: this.calculateSearchArea(highDensityCells, stepX, stepY)
        };
    }

    /**
     * 计算需要搜索的区域
     */
    private calculateSearchArea(
        highDensityCells: Array<{ centerX: number; centerY: number }>, 
        stepX: number, 
        stepY: number
    ): Bounds | null {
        if (highDensityCells.length === 0) return null;
        
        let minX = highDensityCells[0].centerX;
        let maxX = highDensityCells[0].centerX;
        let minY = highDensityCells[0].centerY;
        let maxY = highDensityCells[0].centerY;
        
        for (const cell of highDensityCells) {
            minX = Math.min(minX, cell.centerX);
            maxX = Math.max(maxX, cell.centerX);
            minY = Math.min(minY, cell.centerY);
            maxY = Math.max(maxY, cell.centerY);
        }
        
        // 扩展搜索区域以包含边界
        return {
            x1: minX - stepX,
            y1: minY - stepY,
            x2: maxX + stepX,
            y2: maxY + stepY
        };
    }

    /**
     * 策略2：目标聚类分析
     */
    targetClusteringMethod(clusterRadius?: number): {
        method: string;
        clusters: Array<{
            targets: Target[];
            center: Point;
            size: number;
            density: number;
        }>;
        totalClusters: number;
        searchAreas: Array<{
            x1: number;
            y1: number;
            x2: number;
            y2: number;
            cluster: {
                targets: Target[];
                center: Point;
                size: number;
                density: number;
            };
        }>;
    } {
        if (!clusterRadius) {
            clusterRadius = this.radius * 1.5; // 默认聚类半径
        }
        
        const clusters: Target[][] = [];
        const visited = new Set<number>();
        
        for (let i = 0; i < this.targets.length; i++) {
            if (visited.has(i)) continue;
            
            const cluster: Target[] = [this.targets[i]];
            visited.add(i);
            
            // 寻找邻近目标
            for (let j = i + 1; j < this.targets.length; j++) {
                if (visited.has(j)) continue;
                
                if (this.distance(this.targets[i], this.targets[j]) <= clusterRadius) {
                    cluster.push(this.targets[j]);
                    visited.add(j);
                }
            }
            
            if (cluster.length > 1) {
                clusters.push(cluster);
            }
        }
        
        // 计算每个聚类的中心和质量
        const clusterInfo = clusters.map(cluster => {
            const centerX = cluster.reduce((sum, t) => sum + t.x, 0) / cluster.length;
            const centerY = cluster.reduce((sum, t) => sum + t.y, 0) / cluster.length;
            
            return {
                targets: cluster,
                center: { x: centerX, y: centerY },
                size: cluster.length,
                density: cluster.length / (Math.PI * clusterRadius * clusterRadius)
            };
        });
        
        // 按聚类大小排序
        clusterInfo.sort((a, b) => b.size - a.size);
        
        return {
            method: 'target_clustering',
            clusters: clusterInfo,
            totalClusters: clusters.length,
            searchAreas: this.getClusterSearchAreas(clusterInfo)
        };
    }

    /**
     * 获取聚类搜索区域
     */
    private getClusterSearchAreas(clusterInfo: Array<{ targets: Target[] }>): Array<{
        x1: number;
        y1: number;
        x2: number;
        y2: number;
        cluster: { targets: Target[]; center: Point; size: number; density: number };
    }> {
        return clusterInfo.map(cluster => {
            const targets = cluster.targets;
            let minX = targets[0].x, maxX = targets[0].x;
            let minY = targets[0].y, maxY = targets[0].y;
            
            for (const target of targets) {
                minX = Math.min(minX, target.x);
                maxX = Math.max(maxX, target.x);
                minY = Math.min(minY, target.y);
                maxY = Math.max(maxY, target.y);
            }
            
            return {
                x1: minX - this.radius,
                y1: minY - this.radius,
                x2: maxX + this.radius,
                y2: maxY + this.radius,
                cluster: cluster as any
            };
        });
    }

    /**
     * 策略3：边界框快速筛选
     */
    boundingBoxMethod(): {
        method: string;
        intersectionArea: Bounds | null;
        boundingBoxes: Array<BoundingBox>;
        searchArea: Bounds | null;
    } {
        // 为每个目标创建边界框
        const boundingBoxes: BoundingBox[] = this.targets.map(target => ({
            x1: target.x - this.radius,
            y1: target.y - this.radius,
            x2: target.x + this.radius,
            y2: target.y + this.radius,
            target: target
        }));
        
        // 计算所有边界框的交集区域
        const intersectionArea = this.calculateIntersectionArea(boundingBoxes);
        
        // 在交集区域内进行精细搜索
        if (intersectionArea) {
            return {
                method: 'bounding_box',
                intersectionArea,
                boundingBoxes,
                searchArea: intersectionArea
            };
        } else {
            // 如果没有交集，使用密度最高的区域
            return this.densityBasedSearch();
        }
    }

    /**
     * 计算边界框交集
     */
    private calculateIntersectionArea(boundingBoxes: BoundingBox[]): Bounds | null {
        if (boundingBoxes.length === 0) return null;
        
        let intersection: Bounds = { ...boundingBoxes[0] };
        
        for (let i = 1; i < boundingBoxes.length; i++) {
            const box = boundingBoxes[i];
            intersection.x1 = Math.max(intersection.x1, box.x1);
            intersection.y1 = Math.max(intersection.y1, box.y1);
            intersection.x2 = Math.min(intersection.x2, box.x2);
            intersection.y2 = Math.min(intersection.y2, box.y2);
            
            if (intersection.x1 > intersection.x2 || intersection.y1 > intersection.y2) {
                return null; // 没有交集
            }
        }
        
        return intersection;
    }

    /**
     * 基于密度的搜索
     */
    private densityBasedSearch(): {
        method: string;
        bestCell: { centerX: number; centerY: number; density: number } | null;
        searchArea: Bounds;
    } {
        const gridSize = 10;
        const stepX = (this.bounds.x2 - this.bounds.x1) / gridSize;
        const stepY = (this.bounds.y2 - this.bounds.y1) / gridSize;
        
        let maxDensity = 0;
        let bestCell: { centerX: number; centerY: number; density: number } | null = null;
        
        for (let i = 0; i < gridSize; i++) {
            for (let j = 0; j < gridSize; j++) {
                const centerX = this.bounds.x1 + (i + 0.5) * stepX;
                const centerY = this.bounds.y1 + (j + 0.5) * stepY;
                
                let density = 0;
                for (const target of this.targets) {
                    if (this.distance({ x: centerX, y: centerY }, target) <= this.radius) {
                        density++;
                    }
                }
                
                if (density > maxDensity) {
                    maxDensity = density;
                    bestCell = { centerX, centerY, density };
                }
            }
        }
        
        return {
            method: 'density_based',
            bestCell,
            searchArea: {
                x1: bestCell!.centerX - stepX,
                y1: bestCell!.centerY - stepY,
                x2: bestCell!.centerX + stepX,
                y2: bestCell!.centerY + stepY
            }
        };
    }

    /**
     * 综合优化方法
     */
    comprehensiveOptimizedMethod(): OptimizationResult {
        const results: Record<string, any> = {};
        
        // 步骤1：空间分区
        console.log('步骤1：空间分区分析...');
        results.spatialPartition = this.spatialPartitionMethod(15);
        
        // 步骤2：目标聚类
        console.log('步骤2：目标聚类分析...');
        results.clustering = this.targetClusteringMethod();
        
        // 步骤3：边界框筛选
        console.log('步骤3：边界框筛选...');
        results.boundingBox = this.boundingBoxMethod();
        
        // 步骤4：确定最终搜索区域
        const searchAreas = this.determineFinalSearchAreas(results);
        
        // 步骤5：在缩小区域内进行精确搜索
        console.log('步骤5：精确搜索...');
        const finalResult = this.preciseSearchInAreas(searchAreas);
        
        return {
            optimizationSteps: results,
            searchAreas,
            finalResult,
            performance: this.calculatePerformanceMetrics(results)
        };
    }

    /**
     * 确定最终搜索区域
     */
    private determineFinalSearchAreas(results: Record<string, any>): SearchArea[] {
        const areas: SearchArea[] = [];
        
        // 从空间分区结果
        if (results.spatialPartition.searchArea) {
            areas.push({
                area: results.spatialPartition.searchArea,
                method: 'spatial_partition',
                priority: results.spatialPartition.maxDensity
            });
        }
        
        // 从聚类结果
        for (const clusterArea of results.clustering.searchAreas) {
            areas.push({
                area: clusterArea,
                method: 'clustering',
                priority: clusterArea.cluster.size
            });
        }
        
        // 从边界框结果
        if (results.boundingBox.searchArea) {
            areas.push({
                area: results.boundingBox.searchArea,
                method: 'bounding_box',
                priority: 1
            });
        }
        
        // 按优先级排序，去重
        areas.sort((a, b) => b.priority - a.priority);
        
        // 合并重叠区域
        return this.mergeOverlappingAreas(areas);
    }

    /**
     * 合并重叠区域
     */
    private mergeOverlappingAreas(areas: SearchArea[]): SearchArea[] {
        if (areas.length <= 1) return areas;
        
        const merged: SearchArea[] = [];
        const used = new Set<number>();
        
        for (let i = 0; i < areas.length; i++) {
            if (used.has(i)) continue;
            
            let currentArea = areas[i].area;
            used.add(i);
            
            for (let j = i + 1; j < areas.length; j++) {
                if (used.has(j)) continue;
                
                if (this.areasOverlap(currentArea, areas[j].area)) {
                    currentArea = this.mergeAreas(currentArea, areas[j].area);
                    used.add(j);
                }
            }
            
            merged.push({
                area: currentArea,
                methods: [areas[i].method],
                priority: areas[i].priority
            });
        }
        
        return merged;
    }

    /**
     * 检查区域是否重叠
     */
    private areasOverlap(area1: Bounds, area2: Bounds): boolean {
        return !(area1.x2 < area2.x1 || area1.x1 > area2.x2 ||
                area1.y2 < area2.y1 || area1.y1 > area2.y2);
    }

    /**
     * 合并两个区域
     */
    private mergeAreas(area1: Bounds, area2: Bounds): Bounds {
        return {
            x1: Math.min(area1.x1, area2.x1),
            y1: Math.min(area1.y1, area2.y1),
            x2: Math.max(area1.x2, area2.x2),
            y2: Math.max(area1.y2, area2.y2)
        };
    }

    /**
     * 在缩小区域内进行精确搜索
     */
    private preciseSearchInAreas(searchAreas: SearchArea[]): CoverageResult {
        let globalMaxCoverage = 0;
        let globalBestPositions: Array<{ x: number; y: number; coverage: number; coveredTargets: Target[] }> = [];
        
        for (const searchArea of searchAreas) {
            const result = this.searchInArea(searchArea.area);
            
            if (result.maxCoverage > globalMaxCoverage) {
                globalMaxCoverage = result.maxCoverage;
                globalBestPositions = result.bestPositions;
            } else if (result.maxCoverage === globalMaxCoverage) {
                globalBestPositions.push(...result.bestPositions);
            }
        }
        
        return {
            center: globalBestPositions.length > 0 ? globalBestPositions[0] : null,
            coveredCount: globalMaxCoverage,
            coveredTargets: globalBestPositions.length > 0 ? globalBestPositions[0].coveredTargets : [],
            coverageRatio: globalMaxCoverage / this.targets.length,
            radius: this.radius
        };
    }

    /**
     * 在指定区域内搜索
     */
    private searchInArea(area: Bounds): {
        maxCoverage: number;
        bestPositions: Array<{ x: number; y: number; coverage: number; coveredTargets: Target[] }>;
    } {
        const gridSize = 30;
        const stepX = (area.x2 - area.x1) / gridSize;
        const stepY = (area.y2 - area.y1) / gridSize;
        
        let maxCoverage = 0;
        let bestPositions: Array<{ x: number; y: number; coverage: number; coveredTargets: Target[] }> = [];
        
        for (let i = 0; i <= gridSize; i++) {
            for (let j = 0; j <= gridSize; j++) {
                const x = area.x1 + i * stepX;
                const y = area.y1 + j * stepY;
                
                let coverage = 0;
                const coveredTargets: Target[] = [];
                
                for (const target of this.targets) {
                    if (this.distance({ x, y }, target) <= this.radius) {
                        coverage++;
                        coveredTargets.push(target);
                    }
                }
                
                if (coverage > maxCoverage) {
                    maxCoverage = coverage;
                    bestPositions = [{ x, y, coverage, coveredTargets }];
                } else if (coverage === maxCoverage && coverage > 0) {
                    bestPositions.push({ x, y, coverage, coveredTargets });
                }
            }
        }
        
        return { maxCoverage, bestPositions };
    }

    /**
     * 计算性能指标
     */
    private calculatePerformanceMetrics(results: Record<string, any>): {
        originalArea: number;
        optimizedArea: number;
        reductionRatio: number;
        targetCount: number;
    } {
        const originalSearchArea = (this.bounds.x2 - this.bounds.x1) * (this.bounds.y2 - this.bounds.y1);
        let optimizedSearchArea = 0;
        
        for (const result of Object.values(results)) {
            if (result.searchArea) {
                const area = (result.searchArea.x2 - result.searchArea.x1) * 
                           (result.searchArea.y2 - result.searchArea.y1);
                optimizedSearchArea += area;
            }
        }
        
        return {
            originalArea: originalSearchArea,
            optimizedArea: optimizedSearchArea,
            reductionRatio: 1 - (optimizedSearchArea / originalSearchArea),
            targetCount: this.targets.length
        };
    }
}

// 辅助类型定义
interface BoundingBox extends Bounds {
    target: Target;
}

// 使用示例函数
export function demonstrateOptimizedCoverage(): OptimizationResult {
    const occ = new OptimizedCircleCoverage();
    
    // 生成大量目标点进行测试
    const targets: Target[] = [];
    for (let i = 0; i < 100; i++) {
        targets.push({
            x: Math.random() * 100,
            y: Math.random() * 100,
            id: i
        });
    }
    
    const radius = 10;
    const bounds: Bounds = { x1: 0, y1: 0, x2: 100, y2: 100 };
    
    occ.setData(targets, radius, bounds);
    
    console.log('=== 优化算法测试 ===');
    console.log('目标数量:', targets.length);
    console.log('搜索半径:', radius);
    
    const result = occ.comprehensiveOptimizedMethod();
    
    console.log('\n=== 优化结果 ===');
    console.log('最终覆盖数:', result.finalResult.coveredCount);
    console.log('搜索区域数量:', result.finalResult.searchAreas?.length || 0);
    console.log('性能提升:', (result.performance.reductionRatio * 100).toFixed(2) + '%');
    
    return result;
}

// 导出类型定义
export type {
    Point,
    Target,
    Bounds,
    CoverageResult,
    SearchArea,
    OptimizationResult
};