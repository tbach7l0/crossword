import sys

from crossword import *
from queue import Queue

class CrosswordCreator():

    def __init__(self, crossword):
        """
        Create new CSP crossword generate.
        """
        self.crossword = crossword
        self.domains = {
            var: self.crossword.words.copy()
            for var in self.crossword.variables
        }

    def letter_grid(self, assignment):
        """
        Return 2D array representing a given assignment.
        """
        letters = [
            [None for _ in range(self.crossword.width)]
            for _ in range(self.crossword.height)
        ]
        for variable, word in assignment.items():
            direction = variable.direction
            for k in range(len(word)):
                i = variable.i + (k if direction == Variable.DOWN else 0)
                j = variable.j + (k if direction == Variable.ACROSS else 0)
                letters[i][j] = word[k]
        return letters

    def print(self, assignment):
        """
        Print crossword assignment to the terminal.
        """
        letters = self.letter_grid(assignment)
        for i in range(self.crossword.height):
            for j in range(self.crossword.width):
                if self.crossword.structure[i][j]:
                    print(letters[i][j] or " ", end="")
                else:
                    print("█", end="")
            print()

    def save(self, assignment, filename):
        """
        Save crossword assignment to an image file.
        """
        from PIL import Image, ImageDraw, ImageFont
        cell_size = 100
        cell_border = 2
        interior_size = cell_size - 2 * cell_border
        letters = self.letter_grid(assignment)

        # Create a blank canvas
        img = Image.new(
            "RGBA",
            (self.crossword.width * cell_size,
             self.crossword.height * cell_size),
            "black"
        )
        font = ImageFont.truetype("assets/fonts/OpenSans-Regular.ttf", 80)
        draw = ImageDraw.Draw(img)

        for i in range(self.crossword.height):
            for j in range(self.crossword.width):

                rect = [
                    (j * cell_size + cell_border,
                     i * cell_size + cell_border),
                    ((j + 1) * cell_size - cell_border,
                     (i + 1) * cell_size - cell_border)
                ]
                if self.crossword.structure[i][j]:
                    draw.rectangle(rect, fill="white")
                    if letters[i][j]:
                        _, _, w, h = draw.textbbox((0, 0), letters[i][j], font=font)
                        draw.text(
                            (rect[0][0] + ((interior_size - w) / 2),
                             rect[0][1] + ((interior_size - h) / 2) - 10),
                            letters[i][j], fill="black", font=font
                        )

        img.save(filename)

    def solve(self):
        """
        Enforce node and arc consistency, and then solve the CSP.
        """
        self.enforce_node_consistency()
        self.ac3()
        return self.backtrack(dict())

    def enforce_node_consistency(self):
        """
        Update `self.domains` such that each variable is node-consistent.
        (Remove any values that are inconsistent with a variable's unary
         constraints; in this case, the length of the word.)
        """
        for var in self.crossword.variables:
            cur=self.domains[var].copy()
            for val in self.domains[var]:
                if var.length!=len(val):
                    cur.remove(val)
            self.domains[var]=cur

    def revise(self, x, y):
        """
        Make variable `x` arc consistent with variable `y`.
        To do so, remove values from `self.domains[x]` for which there is no
        possible corresponding value for `y` in `self.domains[y]`.

        Return True if a revision was made to the domain of `x`; return
        False if no revision was made.
        """
        ans=False
        if y in self.crossword.neighbors(x):
            cur=self.domains[x].copy()
            for x_val in self.domains[x]:
                i, j =self.crossword.overlaps[x,y]
                find=False
                for y_val in self.domains[y]:
                    if y_val!=x_val and y_val[j]==x_val[i]:
                        find=True
                        break
                if find==False:
                    cur.remove(x_val)
                    ans=True
            self.domains[x]=cur
        return ans
    def ac3(self, arcs=None):
        """
        Update `self.domains` such that each variable is arc consistent.
        If `arcs` is None, begin with initial list of all arcs in the problem.
        Otherwise, use `arcs` as the initial list of arcs to make consistent.

        Return True if arc consistency is enforced and no domains are empty;
        return False if one or more domains end up empty.
        """ 
        q=Queue()
        if arcs==None:
            for x in self.crossword.variables:
                for y in self.crossword.neighbors(x):
                    q.put((x,y))
        else:
            for (x,y) in arcs:
                q.put((x,y))
        while not q.empty():
            x,y= q.get()
            if self.revise(x,y):
                for z in self.crossword.neighbors(x):
                    q.put((z,x))
                if len(self.domains[x]) == 0:
                    return False
        return True
        


    def assignment_complete(self, assignment):
        """
        Return True if `assignment` is complete (i.e., assigns a value to each
        crossword variable); return False otherwise.
        """
        if len(assignment)!=len(self.crossword.variables):
            return False
        return True
    def consistent(self, assignment):
        """
        Return True if `assignment` is consistent (i.e., words fit in crossword
        puzzle without conflicting characters); return False otherwise.
        """
        for var in assignment:
            if len(assignment[var])!=var.length:
                return False
        if len(assignment)!=len(set(assignment.values())):
            return False
        for var1 in assignment:
            for var2 in assignment:
                if var2 in self.crossword.neighbors(var1):
                    i, j=self.crossword.overlaps[var1,var2]
                    if assignment[var1][i]!=assignment[var2][j]:
                        return False
        return True

    def order_domain_values(self, var, assignment):
        """
        Return a list of values in the domain of `var`, in order by
        the number of values they rule out for neighboring variables.
        The first value in the list, for example, should be the one
        that rules out the fewest values among the neighbors of `var`.
        """
        counts=dict()
        for val in self.domains[var]:
            counts[val]=0
            for neighbor in self.crossword.neighbors(var):
                # tu tuong giong nhung ko the dung lai ham revise duoc
                if neighbor not in assignment:
                    i,j =self.crossword.overlaps[var,neighbor]
                    for val_neighbor in self.domains[neighbor]:
                        if val[i]!=val_neighbor[j]:
                            counts[val]+=1
        ans_list=[]
        for val in counts:
            ans_list.append((val,counts[val]))
        cur=sorted(ans_list, key=lambda var: var[1])
        for i in range(len(cur)):
            cur[i]=cur[i][0]
        return cur

    def select_unassigned_variable(self, assignment):
        """
        Return an unassigned variable not already part of `assignment`.
        Choose the variable with the minimum number of remaining values
        in its domain. If there is a tie, choose the variable with the highest
        degree. If there is a tie, any of the tied variables are acceptable
        return values.
        """
        unassigned_variable_list=[]
        for var in self.crossword.variables:
            if var not in assignment:
                unassigned_variable_list.append(var)
        ans=unassigned_variable_list[0]
        m=len(self.domains[unassigned_variable_list[0]])
        for var in unassigned_variable_list:
            if len(self.domains[var])<m:
                m=len(self.domains[var])
        list1=[]
        for var in unassigned_variable_list:
            if len(self.domains[var])==m:
                list1.append(var)
        if len(list1)==1:
            return list1[0]
        highest_degree=len(self.crossword.neighbors(list1[0]))
        list2=[]
        for var in list1:
            if len(self.crossword.neighbors(var)) > highest_degree:
                highest_degree=len(self.crossword.neighbors(var))
        for var in list1:
            if len(self.crossword.neighbors(var)) == highest_degree:
                list2.append(var)
        return list2[0]

    def backtrack(self, assignment):
        """
        Using Backtracking Search, take as input a partial assignment for the
        crossword and return a complete assignment if possible to do so.

        `assignment` is a mapping from variables (keys) to words (values).

        If no assignment is possible, return None.
        """
        if self.assignment_complete(assignment):
            return assignment
        cur=self.select_unassigned_variable(assignment)
        for val in self.order_domain_values(cur,assignment):
            assignment[cur]=val
            if self.consistent(assignment):
                result= self.backtrack(assignment)
                if result != None:
                    return result
                #return self.backtrack(assignment): sai
            #else: sai
            del assignment[cur]
            #self.domains[cur].remove(val): sai
        return None


def main():

    # Check usage
    if len(sys.argv) not in [3, 4]:
        sys.exit("Usage: python generate.py structure words [output]")

    # Parse command-line arguments
    structure = sys.argv[1]
    words = sys.argv[2]
    output = sys.argv[3] if len(sys.argv) == 4 else None

    # Generate crossword
    crossword = Crossword(structure, words)
    creator = CrosswordCreator(crossword)
    assignment = creator.solve()

    # Print result
    if assignment is None:
        print("No solution.")
    else:
        creator.print(assignment)
        if output:
            creator.save(assignment, output)


if __name__ == "__main__":
    main()
